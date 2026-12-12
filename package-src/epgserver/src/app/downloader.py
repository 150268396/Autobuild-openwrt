# -*- coding: utf-8 -*-
"""下载模块（OpenWrt 纯同步版）

原 httpx 异步版改为 urllib 同步版，去除了前端回调与全局状态。
"""
import datetime
import gzip
import hashlib
import io
import ipaddress
import json
import os
import re
import socket
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from . import config
from .logger import logger

_JSON_MAX_BYTES = 50 * 1024 * 1024
_EPG_MAX_BYTES = 200 * 1024 * 1024

_PRIVATE_NETS = [
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
]

def _is_safe_http_url(url: str) -> bool:
    try:
        u = urlparse(url)
        if u.scheme not in ("http", "https") or not u.hostname:
            return False
    except Exception:
        return False
    if os.environ.get("IPTV_EPG_ALLOW_PRIVATE", "1") == "1":
        return True
    try:
        for _, _, _, _, sockaddr in socket.getaddrinfo(u.hostname, None):
            ip = ipaddress.ip_address(sockaddr[0])
            if any(ip in net for net in _PRIVATE_NETS):
                return False
        return True
    except Exception:
        return False


def _fetch(url: str, max_bytes: int, timeout: int = 60):
    req = Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "*/*",
    })
    try:
        with urlopen(req, timeout=timeout) as resp:
            chunks, total = [], 0
            while True:
                chunk = resp.read(64 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > max_bytes:
                    return None, f"文件超过 {max_bytes // 1024 // 1024}MB 上限"
                chunks.append(chunk)
            return b"".join(chunks), ""
    except HTTPError as e:
        return None, f"HTTP {e.code}"
    except socket.timeout:
        return None, "超时"
    except URLError as e:
        if isinstance(getattr(e, "reason", None), socket.timeout):
            return None, "超时"
        return None, f"请求失败: {e.reason}"
    except Exception as e:
        return None, f"未知错误: {e}"


def _atomic_write(path: Path, data: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def replace_date_in_url(url: str, date_str: str) -> str:
    url = url.replace("{date}", date_str)
    return re.sub(r'_(\d{8})\.json$', f'_{date_str}.json', url)


def recent_dates(days: int = 3) -> list:
    today = datetime.date.today()
    return [(today - datetime.timedelta(days=i)).strftime("%Y%m%d") for i in range(days)]


def download_json(url: str, save_path: Path) -> dict:
    result = {"success": False, "url": url, "path": str(save_path), "error": ""}
    if not _is_safe_http_url(url):
        result["error"] = "URL 不允许（协议非法或指向内网）"
        return result
    content, err = _fetch(url, _JSON_MAX_BYTES)
    if content is None:
        result["error"] = err
        return result
    try:
        text = content.decode("utf-8", errors="replace").lstrip("\ufeff")
        json.loads(text)
        _atomic_write(save_path, text.encode("utf-8"))
        result["success"] = True
        result["size"] = save_path.stat().st_size
    except json.JSONDecodeError as e:
        result["error"] = f"JSON 解析失败: {e}"
    except Exception as e:
        result["error"] = f"未知错误: {e}"
    return result


def download_channel_json(channel: dict, dates: list, log_callback=None) -> list:
    results = []
    name = channel.get("name", "未知")
    url_template = channel.get("url", "")
    if not channel.get("enabled", True):
        return results

    today = datetime.date.today()
    for date_str in dates:
        url = replace_date_in_url(url_template, date_str)
        save_name = f"{config.safe_filename(name)}_{date_str}.json"
        save_path = config.JSON_DIR / save_name

        try:
            file_date = datetime.datetime.strptime(date_str, "%Y%m%d").date()
        except ValueError:
            file_date = None
        is_recent = (file_date is not None and file_date >= today)

        if save_path.exists() and not is_recent:
            results.append({"success": True, "skipped": True, "url": url, "path": str(save_path)})
            continue

        if log_callback: log_callback(f"[下载] {name} {date_str}")

        result = download_json(url, save_path)
        result["channel_name"] = name
        result["date"] = date_str
        results.append(result)

        if log_callback:
            if result["success"]:
                log_callback(f"[下载] 完成 {name} {date_str}")
            else:
                log_callback(f"[下载] 失败 {name} {date_str} - {result.get('error', '')}")

        time.sleep(config.DOWNLOAD_DELAY)
    return results


def download_all_channels(dates: list, log_callback=None) -> list:
    channels = config.get_channels()
    all_results = []
    for ch in channels:
        if ch.get("enabled", True):
            all_results.extend(download_channel_json(ch, dates, log_callback))
    return all_results


def clean_cache_name(name: str) -> str:
    name = re.sub(r'[^\w\-_.]', '_', str(name or '')).strip(' .')
    if name.endswith('.gz'):
        name = name[:-3]
    if name and not name.endswith('.xml'):
        name += '.xml'
    return name[:80]


def epg_cache_name(source: dict) -> str:
    url = str(source.get("url", "") or "")
    custom = clean_cache_name(source.get("cache_name", ""))
    if custom:
        return custom
    raw = url.split("/")[-1] or "epg.xml"
    raw = re.sub(r'[^\w\-_.]', '_', raw)
    if raw.endswith(".gz"):
        raw = raw[:-3]
    if not raw.lower().endswith(".xml"):
        raw += ".xml"
    stem = raw[:-4] or "epg"
    host = (urlparse(url).netloc or "source").replace(":", "_")
    host = re.sub(r'[^\w\-_.]', '_', host)[:40].strip('._') or "source"
    digest = hashlib.md5((url or stem).encode("utf-8")).hexdigest()[:6]
    return f"{host}_{stem}_{digest}.xml"[:120]


def external_source_suffix(source: dict, cache_name: str = "") -> str:
    """外部源节目 JSON 的短后缀，如 _ext_51zmt / _ext_zsdc。"""
    source = source if isinstance(source, dict) else {}
    raw = str(source.get("suffix") or "").strip()

    # 没有显式 suffix 时，优先用简单的英文 remark（如 pwcn），
    # 中文/带括号的 remark 不用，改用域名里最像品牌的那一段。
    if not raw:
        remark = str(source.get("remark") or "").strip()
        if re.fullmatch(r'[0-9A-Za-z_-]+', remark):
            raw = remark

    if not raw:
        host = (urlparse(str(source.get("url", "") or "")).netloc or "").split(":")[0].lower()
        labels = [x for x in host.split(".") if x]
        skip = {"epg", "www", "api", "xml", "source", "com", "net", "org",
                "top", "cn", "io", "me", "tv", "xyz", "eu"}
        raw = next((x for x in labels if x not in skip), "")

    if not raw:
        raw = Path(cache_name).stem if cache_name else "epg"

    safe = re.sub(r'[^0-9A-Za-z]+', '_', raw).strip('_')[:32] or "epg"
    return f"_ext_{safe}"


def download_epg_source(source: dict, log_callback=None, index: int = 1, total: int = 1, max_retries: int = 2) -> dict:
    url = source.get("url", "")
    if not url:
        return {"success": False, "error": "URL 为空"}
    if not _is_safe_http_url(url):
        return {"success": False, "error": "URL 不允许（协议非法或指向内网）"}

    save_name = epg_cache_name(source)
    if log_callback:
        log_callback(f"[下载] EPG源({index}/{total}) {url} -> {save_name}")

    raw, err = None, ""
    for attempt in range(max_retries + 1):
        raw, err = _fetch(url, _EPG_MAX_BYTES)
        if raw is not None:
            break
        retriable = ("超时" in err) or ("请求失败" in err) or ("HTTP 5" in err)
        if attempt < max_retries and retriable:
            if log_callback:
                log_callback(f"[下载] 第 {attempt + 1} 次失败({err})，重试中...")
            time.sleep(2 * (attempt + 1))
            continue
        break

    if raw is None:
        if log_callback: log_callback(f"[失败] EPG源({index}/{total}) {url} - {err}")
        return {"success": False, "error": err}

    if url.endswith(".gz") or raw[:2] == b"\x1f\x8b":
        try:
            with gzip.GzipFile(fileobj=io.BytesIO(raw)) as gz:
                raw = gz.read(_EPG_MAX_BYTES + 1)
        except Exception:
            pass
        if len(raw) > _EPG_MAX_BYTES:
            return {"success": False, "error": "解压后大小超限"}

    xml_text = raw.decode("utf-8", errors="replace").replace("\r\n", "\n")
    if not xml_text.strip():
        return {"success": False, "error": "内容为空"}

    save_path = config.EPG_CACHE_DIR / save_name
    _atomic_write(save_path, xml_text.encode("utf-8"))
    
    if log_callback: log_callback(f"[成功] EPG源({index}/{total}) {url}")
    return {"success": True, "path": str(save_path)}


def download_all_epg_sources(log_callback=None) -> list:
    sources = [s for s in config.get_epg_sources() if s.get("enabled", True)]
    results = []
    for idx, src in enumerate(sources, 1):
        r = download_epg_source(src, log_callback, idx, len(sources))
        if r:
            results.append(r)
    return results


def cleanup_old_files(log_callback=None) -> list:
    today = datetime.date.today()
    cutoff_str = (today - datetime.timedelta(days=6)).strftime("%Y%m%d")
    deleted = []

    def do_log(msg):
        if log_callback: log_callback(msg)

    for f in config.JSON_DIR.glob("*.json"):
        try:
            m = re.search(r"_(\d{8})\.json$", f.name)
            if m:
                if m.group(1) < cutoff_str:
                    f.unlink()
                    do_log(f"[清理] 删除过期 JSON: {f.name}")
            elif time.time() - f.stat().st_mtime > config.JSON_RETENTION_DAYS * 86400:
                f.unlink()
                do_log(f"[清理] 删除过期 JSON(按mtime): {f.name}")
        except OSError:
            pass

    epg_cache = config.EPG_CACHE_DIR
    if epg_cache.exists():
        for pattern in ("*.xml", "*.xml.disabled"):
            for f in epg_cache.glob(pattern):
                try:
                    if time.time() - f.stat().st_mtime > 7 * 86400:
                        f.unlink()
                        do_log(f"[清理] 删除过期EPG缓存: {f.name}")
                except OSError:
                    pass

    return deleted