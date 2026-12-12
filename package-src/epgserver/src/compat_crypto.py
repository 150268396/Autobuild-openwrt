# -*- coding: utf-8 -*-
"""Crypto.Cipher 兼容层 —— 调系统 openssl 命令"""
import subprocess
import types


def _openssl(encrypt: bool, cipher_name: str, key_hex: str, data: bytes) -> bytes:
    cmd = ["openssl", "enc", f"-{cipher_name}", "-K", key_hex, "-nopad", "-nosalt"]
    if not encrypt:
        cmd.append("-d")
    try:
        p = subprocess.run(cmd, input=data, capture_output=True, check=True)
    except FileNotFoundError:
        raise RuntimeError("compat_crypto 需要 openssl 命令，请 opkg install openssl-util")
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"openssl 加密/解密失败: {e.stderr.decode(errors='replace')}")
    return p.stdout


class _CipherBase:
    def __init__(self, key: bytes, openssl_name: str):
        self.key = key
        self._name = openssl_name

    def encrypt(self, data: bytes) -> bytes:
        return _openssl(True, self._name, self.key.hex(), data)

    def decrypt(self, data: bytes) -> bytes:
        return _openssl(False, self._name, self.key.hex(), data)


class DES3:
    MODE_ECB = 1
    @staticmethod
    def new(key: bytes, mode: int):
        if len(key) != 24:
            raise ValueError(f"DES3 key 需 24 字节，当前 {len(key)}")
        return _CipherBase(key, "des-ede3")


class DES:
    MODE_ECB = 1
    @staticmethod
    def new(key: bytes, mode: int):
        if len(key) != 8:
            raise ValueError(f"DES key 需 8 字节，当前 {len(key)}")
        # OpenSSL 3.x 的单 DES(des-ecb) 在 legacy provider 里，OpenWrt 构建通常不带。
        # 用 des-ede3 + key 重复三次等价实现单 DES（k1=k2=k3 时 3DES 退化为单 DES），
        # des-ede3 在 default provider 中，OpenSSL 1.1/3.x 均可用。
        return _CipherBase(key * 3, "des-ede3")


Cipher = types.ModuleType("Crypto.Cipher")
Cipher.DES3 = DES3
Cipher.DES = DES

Crypto = types.ModuleType("Crypto")
Crypto.Cipher = Cipher