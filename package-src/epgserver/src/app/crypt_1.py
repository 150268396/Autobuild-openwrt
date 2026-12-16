# -*- coding: utf-8 -*-
"""3DES/DES 加密工具（OpenWrt 版）

反推 key 的输出规则（全部走 print）：
- 开始：打印扫描范围和进程数
- 过程中：每 30 秒或每 5% 打一次（先到先打），带速度、剩余时间
- 成功：打印 key、试了多少、耗时，并写 /mnt/sda1/iptv-data/config/key.txt
- 失败：打印已试数量、耗时
"""
import datetime
import os
import time
from concurrent.futures import ProcessPoolExecutor, FIRST_COMPLETED, wait as futures_wait
from pathlib import Path

try:
    from Crypto.Cipher import DES3, DES
except ImportError:
    # OpenWrt 软件源通常没有 pycryptodome：直接 import app.crypt_1 时也要能用
    # compat_crypto（openssl 子进程）兜底，而不是让整个模块 ImportError。
    import compat_crypto
    DES3, DES = compat_crypto.DES3, compat_crypto.DES


class PRPCrypt:
    def __init__(self, key: str):
        if len(key) == 8:
            self.key_bytes = key.encode()
            self.is_single_des = True
        else:
            self.key_bytes = key.ljust(24, "0")[:24].encode()
            self.is_single_des = False
        self.mode = DES3.MODE_ECB

    def _make_cipher(self):
        if self.is_single_des:
            return DES.new(self.key_bytes, DES.MODE_ECB)
        return DES3.new(self.key_bytes, self.mode)

    def encrypt(self, text: str) -> str:
        pad_len = 8 - len(text.encode("utf-8")) % 8
        padded = text.encode("utf-8") + bytes([pad_len] * pad_len)
        return self._make_cipher().encrypt(padded).hex()

    def decrypt(self, text: str) -> str:
        raw = bytes.fromhex(text)
        plain = self._make_cipher().decrypt(raw)
        # 标准 PKCS#7 去填充：末字节即填充长度（1..8），只去掉尾部填充，
        # 不动正文里可能出现的 0x08 等字节。
        if plain:
            pad = plain[-1]
            if 1 <= pad <= 8 and plain[-pad:] == bytes([pad]) * pad:
                plain = plain[:-pad]
        return plain.decode("utf-8", errors="ignore")


def _scan_key_chunk(task):
    lo, hi, raw = task
    for x in range(lo, hi):
        k = ("%08d" % x).encode()
        try:
            plain = DES.new(k, DES.MODE_ECB).decrypt(raw)
            if b"$$CTC" in plain:
                return k.decode()
        except Exception:
            pass
    return None


def _default_workers() -> int:
    try:
        n = len(os.sched_getaffinity(0))
    except (AttributeError, OSError):
        n = os.cpu_count() or 1
    return max(1, min(4, n))


def _make_executor(workers: int):
    try:
        import multiprocessing as mp
        ctx = mp.get_context("fork")
        return ProcessPoolExecutor(max_workers=workers, mp_context=ctx)
    except (ImportError, ValueError, OSError, AttributeError):
        from concurrent.futures import ThreadPoolExecutor
        return ThreadPoolExecutor(max_workers=1)


def _save_key_backup(key: str) -> str:
    try:
        path = Path(os.environ.get("IPTV_DATA_DIR", "/mnt/sda1/iptv-data")) / "config" / "key.txt"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S}\n"
            f"找到的加密 KEY：{key}\n"
            f"该 KEY 也已写入 app_config.json 的 telecom_huawei.key 字段。\n",
            encoding="utf-8",
        )
        return str(path)
    except OSError:
        return ""


def find_key_parallel(Authenticator: str, max_iters: int = 100_000_000,
                      workers: int = 0, chunk_size: int = 250_000) -> list:
    auth_clean = "".join(Authenticator.split())
    try:
        raw = bytes.fromhex(auth_clean)
    except ValueError:
        print("[反推] [失败] Authenticator 不是合法的 hex 字符串")
        return []
    if not raw or len(raw) % 8:
        print(f"[反推] [失败] Authenticator 长度 {len(raw)} 不是 8 的倍数")
        return []

    total = max(0, min(int(max_iters), 100_000_000))
    if total <= 0:
        return []
    workers = max(1, min(int(workers or _default_workers()), 8))
    chunk = max(10_000, int(chunk_size))

    print(f"[反推] 开始扫描 00000000 ~ {total - 1:08d}（共 {total:,} 个，{workers} 进程）")

    started = time.time()
    tested = 0
    found = []
    pending = {}
    _last = {"t": 0.0, "pct": -5}

    def _report():
        now = time.time()
        elapsed = now - started
        if elapsed <= 0:
            return
        pct = int(tested * 100 / total) if total else 0
        if _last["t"] == 0 or now - _last["t"] >= 30 or pct - _last["pct"] >= 5:
            speed = tested / elapsed
            eta = (total - tested) / speed if speed else 0
            print(
                f"[反推] {pct:3d}% ({tested:,}/{total:,})  "
                f"{speed:,.0f} 次/秒  剩余约 {eta/60:.1f} 分钟",
                flush=True,
            )
            _last["t"] = now
            _last["pct"] = pct

    def submit_range(ex, lo):
        hi = min(total, lo + chunk)
        fut = ex.submit(_scan_key_chunk, (lo, hi, raw))
        pending[fut] = hi - lo
        return hi

    ex = _make_executor(workers)
    try:
        next_lo = 0
        while next_lo < total and len(pending) < workers * 2:
            next_lo = submit_range(ex, next_lo)

        while pending:
            done, _ = futures_wait(list(pending.keys()),
                                   return_when=FIRST_COMPLETED, timeout=1.0)
            for fut in done:
                size = pending.pop(fut, 0)
                tested += size
                try:
                    hit = fut.result()
                except Exception:
                    hit = None
                if hit:
                    found.append(hit)
            if found:
                break
            _report()
            while next_lo < total and len(pending) < workers * 2:
                next_lo = submit_range(ex, next_lo)
    finally:
        for fut in pending:
            fut.cancel()
        ex.shutdown(wait=False, cancel_futures=True)

    elapsed = time.time() - started

    if found:
        key = found[0]
        print(f"[反推] [成功] 找到 key = {key}")
        print(f"[反推]     试了 {tested:,} 个，用时 {elapsed:.0f} 秒")
        backup = _save_key_backup(key)
        if backup:
            print(f"[反推]     已备份至 {backup}")
    else:
        print(f"[反推] [失败] 未找到（已试 {tested:,}/{total:,} 个，用时 {elapsed:.0f} 秒）")
        print("[反推]     可能原因：key 不是 8 位数字 / Authenticator 不是这种格式生成的")

    return found


def find_key(Authenticator: str, max_iters: int = 100_000_000) -> list:
    return find_key_parallel(Authenticator, max_iters)


if __name__ == "__main__":
    find_key("请输入 Authenticator hex 字符串", max_iters=10_000_000)
