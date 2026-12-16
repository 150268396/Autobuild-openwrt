# -*- coding: utf-8 -*-
"""requests 兼容层 —— 用标准库 urllib 实现"""
import json as _json
import re
import socket
import urllib.error
import urllib.parse
import urllib.request
import http.cookiejar


class exceptions:
    class RequestException(IOError): pass
    class HTTPError(RequestException): pass
    class ConnectionError(RequestException): pass
    class Timeout(RequestException): pass
    class ConnectTimeout(Timeout): pass
    class ReadTimeout(Timeout): pass


def _make_cookie(name, value):
    return http.cookiejar.Cookie(
        version=0, name=name, value=value,
        port=None, port_specified=False,
        domain="", domain_specified=False, domain_initial_dot=False,
        path="/", path_specified=True, secure=False,
        expires=None, discard=True, comment=None, comment_url=None, rest=None,
    )


class _CookieJar(http.cookiejar.CookieJar):
    def get_dict(self):
        return {c.name: c.value for c in self}

    # 对齐 requests 的 RequestsCookieJar 常用接口（telecom_auth 用 cookies.items()）
    def items(self):
        return [(c.name, c.value) for c in self]

    def keys(self):
        return [c.name for c in self]

    def values(self):
        return [c.value for c in self]

    def get(self, name, default=None):
        for c in self:
            if c.name == name:
                return c.value
        return default

    def update(self, other):
        if isinstance(other, dict):
            for k, v in other.items():
                self.set_cookie(_make_cookie(k, str(v)))
        elif other is not None:
            for c in other:
                self.set_cookie(c)

    def set(self, name, value, **_):
        self.set_cookie(_make_cookie(name, str(value)))


class Response:
    def __init__(self, raw, url, status=200):
        self._raw = raw
        self.url = url
        self.status_code = status
        self.encoding = None  # 与 requests 一致：可显式指定解码编码
        try:
            self.headers = dict(raw.headers.items())
        except Exception:
            self.headers = {}
        # 解析 Set-Cookie，暴露 .cookies（telecom_auth 等依赖此属性）
        self.cookies = _CookieJar()
        try:
            raw_headers = getattr(raw, "headers", None)
            values = raw_headers.get_all("Set-Cookie") if raw_headers is not None else None
            if values is None and "Set-Cookie" in self.headers:
                values = [self.headers["Set-Cookie"]]
            for v in values or []:
                pair = str(v).split(";", 1)[0]
                if "=" in pair:
                    k, _, val = pair.partition("=")
                    self.cookies.set_cookie(_make_cookie(k.strip(), val.strip()))
        except Exception:
            pass
        self._content = raw.read() if hasattr(raw, "read") else b""

    @property
    def content(self):
        return self._content

    @property
    def text(self):
        enc = self.encoding or "utf-8"
        if not self.encoding:
            m = re.search(r'charset=([\w-]+)', self.headers.get("Content-Type", ""), re.I)
            if m:
                enc = m.group(1)
        return self._content.decode(enc, errors="replace")

    def json(self):
        return _json.loads(self.text)

    def raise_for_status(self):
        if 400 <= self.status_code < 600:
            raise exceptions.HTTPError(f"HTTP {self.status_code}")

    def __enter__(self): return self
    def __exit__(self, *a): return False


class Session:
    def __init__(self):
        self.cookies = _CookieJar()
        self.headers = {}
        self._opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.cookies)
        )

    def _request(self, method, url, params=None, data=None, headers=None, timeout=None, cookies=None):
        if cookies:
            self.cookies.update(cookies)
        if params:
            sep = "&" if "?" in url else "?"
            url = f"{url}{sep}{urllib.parse.urlencode(params, doseq=True)}"

        merged = {"User-Agent": "Mozilla/5.0"}
        merged.update(self.headers or {})
        if headers:
            merged.update(headers)

        body = None
        if data is not None:
            if isinstance(data, dict):
                body = urllib.parse.urlencode(data, doseq=True).encode("utf-8")
                merged.setdefault("Content-Type", "application/x-www-form-urlencoded")
            elif isinstance(data, str):
                body = data.encode("utf-8")
            elif isinstance(data, bytes):
                body = data
            else:
                raise ValueError(f"不支持的 data 类型: {type(data)}")

        req = urllib.request.Request(url, data=body, headers=merged, method=method)
        try:
            raw = self._opener.open(req, timeout=timeout or 30)
            return Response(raw, raw.geturl(), getattr(raw, "status", 200))
        except urllib.error.HTTPError as e:
            return Response(e, url, e.code)
        except socket.timeout as e:
            raise exceptions.Timeout(str(e))
        except urllib.error.URLError as e:
            if isinstance(getattr(e, "reason", None), socket.timeout):
                raise exceptions.Timeout(str(e.reason))
            raise exceptions.ConnectionError(str(getattr(e, "reason", e)))
        except Exception as e:
            raise exceptions.RequestException(str(e))

    def get(self, url, params=None, headers=None, timeout=None, cookies=None, **_):
        return self._request("GET", url, params=params, headers=headers, timeout=timeout, cookies=cookies)

    def post(self, url, data=None, headers=None, timeout=None, cookies=None, **_):
        return self._request("POST", url, data=data, headers=headers, timeout=timeout, cookies=cookies)

    def close(self):
        try: self._opener.close()
        except Exception: pass

    def __enter__(self): return self
    def __exit__(self, *a): self.close(); return False


def get(url, **kw): return Session().get(url, **kw)
def post(url, **kw): return Session().post(url, **kw)