"""配置管理模块（OpenWrt 精简融合版）

设计要点：
- 所有 JSON 读写均使用 UTF-8 无 BOM + LF 换行。
- 写入采用"临时文件 + os.replace"原子替换，避免进程崩溃留下半成品。
- 默认值统一用 copy.deepcopy 拷贝，避免调用方修改污染全局常量。
- 整合了移动平台 (yd) 的配置，实现全平台统一管理。
"""
import copy
import contextlib
import datetime as _dt
import json
import os
import re as _re
import uuid
from pathlib import Path
from typing import Any, Optional

from .channel_aliases import CHANNEL_ALIASES as _DEFAULT_CHANNEL_ALIASES

try:
    import fcntl
except ImportError:  # Windows 测试环境
    fcntl = None
try:
    import msvcrt
except ImportError:  # 非 Windows
    msvcrt = None

# ════════════════════════════════════════════════════════════════
# 目录布局（OpenWrt + USB/SSD 版）
#   程序目录   = /mnt/sda1/epgserver
#   DATA_ROOT  = /mnt/sda1/iptv-data   内部数据（JSON、频道缓存、EPG 列表）
#   WEB_ROOT   = /mnt/sda1/iptv        Web 实际输出；/www/iptv 软链接到这里
#   CONFIG_DIR = DATA_ROOT/config      只放 app_config.json 和 key.txt
# ════════════════════════════════════════════════════════════════
DATA_ROOT = Path(os.environ.get("IPTV_DATA_DIR", "/mnt/sda1/iptv-data"))
WEB_ROOT  = Path(os.environ.get("IPTV_WEB_DIR",  "/mnt/sda1/iptv"))

JSON_DIR        = DATA_ROOT / "json"          # 各平台/外部按天节目 JSON
CONFIG_DIR      = DATA_ROOT / "config"        # 只放主配置 + key.txt
CHANNELS_DIR    = DATA_ROOT / "channels"      # huawei/zte/yd 频道缓存
EPG_CACHE_DIR   = DATA_ROOT / "epg_cache"     # 外部 EPG XML 缓存
XML_DIR         = WEB_ROOT
M3U_DIR         = WEB_ROOT / "m3u"

for _d in (JSON_DIR, CONFIG_DIR, CHANNELS_DIR, EPG_CACHE_DIR, XML_DIR, M3U_DIR):
    try:
        _d.mkdir(parents=True, exist_ok=True)
    except OSError as _e:
        # 目录不可建（如 USB 未挂载/只读）时不让整个 CLI 在 import 阶段崩掉，
        # 后续写入会各自报错并提示具体路径。
        print(f"[config] 警告: 无法创建目录 {_d}: {_e}")

# ── 配置文件路径 ──
APP_CONFIG_FILE = CONFIG_DIR / "app_config.json"
KEY_FILE = CONFIG_DIR / "key.txt"

# ── 数据文件路径（config 之外） ──
EPG_CHANNELS_FILE = DATA_ROOT / "epg_channels.json"       # 用户可编辑的主 EPG 频道列表
EPG_CHANNELS_LOCK = DATA_ROOT / ".epg_channels.lock"      # 多进程合并锁
EXTERNAL_CHANNELS_FILE = DATA_ROOT / "external_channels.json"  # 外部 EPG 频道单独存放
CHANNELS_FILE = DATA_ROOT / "channels.json"               # 旧版遗留
EPG_EXTRACT_FILE = DATA_ROOT / "epg_extract.json"         # 旧版遗留

# 各平台专属的频道缓存文件
TELECOM_CHANNELS_FILE = CHANNELS_DIR / "huawei_channels.json"
ZTE_CHANNELS_FILE = CHANNELS_DIR / "zte_channels.json"
YD_CHANNELS_FILE = CHANNELS_DIR / "yd_channels.json"

FCC_PRESETS_FILE = DATA_ROOT / "fcc_presets.json"
GROUP_RULES_FILE = DATA_ROOT / "group_rules.json"
CHANNEL_ALIASES_FILE = DATA_ROOT / "channel_aliases.json"

# EPG 后缀（三个平台各自独立，主 XML 按 active platform 选后缀）
TELECOM_EPG_SUFFIX = "_hw"
ZTE_EPG_SUFFIX = "_zte"
YD_EPG_SUFFIX = "_yd"

DEFAULT_PLATFORM = "huawei"

# 平台映射字典
PLATFORM_LABEL = {
    "huawei": "华为平台",
    "zte": "中兴平台",
    "yd": "移动平台"
}
PLATFORM_EPG_SUFFIX = {
    "huawei": TELECOM_EPG_SUFFIX,
    "zte": ZTE_EPG_SUFFIX,
    "yd": YD_EPG_SUFFIX
}
PLATFORM_XML_NAME = {
    "huawei": "epg_telecom.xml",
    "zte": "epg_zte.xml",
    "yd": "epg_yd.xml"
}
PLATFORM_CHANNELS_FILE = {
    "huawei": TELECOM_CHANNELS_FILE,
    "zte": ZTE_CHANNELS_FILE,
    "yd": YD_CHANNELS_FILE
}
PLATFORM_CONFIG_KEY = {
    "huawei": "telecom_huawei",
    "zte": "telecom_zte",
    "yd": "mobile"
}

# ── 保留策略 ──
JSON_RETENTION_DAYS = 7
DOWNLOAD_DELAY = 0.5


# ════════════════════════════════════════════════════════════════
# 外部 EPG 源（内置样列）
# ════════════════════════════════════════════════════════════════
# 默认全部关闭：需要哪个源，把对应项 enabled 改为 true 再跑 external。
DEFAULT_EPG_SOURCES = [
    {
        "url": "http://epg.51zmt.top:8000/e1.xml.gz",
        "remark": "51zmt",
        "enabled": False,
        "rule": "51zmt",
        "suffix": "51zmt"
    },
    {
        "url": "https://epg.zsdc.eu.org/t.xml.gz",
        "remark": "zsdc",
        "enabled": False,
        "rule": "auto",
        "suffix": "zsdc"
    },
    {
        "url": "https://epg.pw/xmltv/epg_CN.xml",
        "remark": "pwcn",
        "enabled": False,
        "rule": "auto",
        "suffix": "pwcn"
    },
    {
        "url": "https://epg.pw/xmltv/epg_HK.xml",
        "remark": "pwhk",
        "enabled": False,
        "rule": "auto",
        "suffix": "pwhk"
    }
]


# ── 默认设置 ──
DEFAULT_SETTINGS = {
    "xml_gz_enabled": True,
    "telecom_huawei": {
        "enabled": False,
        "platform": DEFAULT_PLATFORM,
        "AuthenticationIP": "http://182.138.3.142:8082",
        "key": "",
        "UserID": "抓包获取",
        "mac": "抓包获取",
        "STBID": "抓包获取",
        "ip": "抓包获取",
        "STBType": "抓包获取",
        "STBVersion": "抓包获取",
        "UserAgent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Authenticator": "抓包得到的长十六进制串",
        "auth_require_key": False,
        "RTP2HTTPD": "http://192.168.6.1:5140",
        "r2h_token": "",
        "enable_group": False,
        "templateName": "抓包获取",
        "areaId": "抓包获取",
        "epg_server_url": "",
        "epgname": "epg.xml",
        "logo_url": "",
        "merge_output_files": True,
        "epg_days": 7,
    },
    "telecom_zte": {
        "enabled": False,
        "server": "http://182.137.9.86:8080",
        "UserID": "抓包获取",
        "Authenticator": "抓包得到的长十六进制串",
        "StbIP": "抓包获取",
        "STBID": "抓包获取",
        "UserToken": "抓包获取",
        "UserGroupNMB": "55",
        "EPGGroupNMB": "",
        "LastTermno": "0",
        "stbinfo": "undefined",
        "UserAgent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "epg_server_url": "",
        "epgname": "epg.xml",
        "logo_url": "",
        "live_proxy": "",
        "replay_proxy": "",
        "enable_group": False,
        "epg_days": 8,
        "rtsp_proxy_enabled": False,
        "rtsp_proxy_port": 554,
        "rtsp_upstream": "",
        "rtsp_upstream_port": 554,
        "rtsp_proxy_bad_server": "",
    },
    "mobile": {
        "enabled": False,
        "PROXY_PREFIX": "http://192.168.6.1:5140/rtp/",
        "USER_ID": "抓包获取",
        "EPG_UID": "抓包获取",
        "USER_TOKEN": "抓包获取",
        "YAUTH": "抓包获取",
        "URL_SEARCH": "http://vipersearch.t.taipan.sca.bcs.ottcn.com:8080/taipan-search//getChannelIndexs.json?channelIndexUrl=http://lvpepg.taipan.sca.bcs.ottcn.com:8084/cms-lvp-epg/epg/getChannelIndexs.shtml&templateIds=26600144,02840",
        "BIMS_ABILITY_STRING": "抓包获取",
        "epg_days": 4
    },
    "telecom_epg_auto_fetch_channels": True,
    "telecom_auto_add_to_epg": True,
}

# ── 默认 FCC 预设 ──
_DEFAULT_FCC_PRESETS = {
    "enabled": False,
    "active": "中国电信",
    "presets": [
        {"name": "中国电信", "server": ""},
        {"name": "中国联通", "server": ""},
        {"name": "中国移动", "server": ""},
    ],
    "rtp_proxy_enabled": False,
    "rtp_proxy": "",
}

# ── 默认分组规则 ──
_DEFAULT_GROUP_RULES = {
    "version": 1,
    "rules": [],
    "default_group": "",
    "auto_apply": False,
}


# ════════════════════════════════════════════════════════════════
# 文件名安全化
# ════════════════════════════════════════════════════════════════

_INVALID_FS = _re.compile(r'[\\/:*?"<>|\x00-\x1f]')

def safe_filename(name: str, max_len: int = 80) -> str:
    s = _INVALID_FS.sub("_", str(name or ""))
    s = s.strip(". ").strip()
    return s[:max_len] or "channel"


def logo_link(logo_base: str, epg_base: str, name: str) -> str:
    """台标 URL：{base}/logo/{安全频道名}.png。base 优先 logo_url，缺省用 epg_server_url。"""
    base = str(logo_base or epg_base or "").strip().rstrip("/")
    if not base:
        return ""
    return f"{base}/logo/{safe_filename(name)}.png"


@contextlib.contextmanager
def _epg_channels_lock():
    """跨进程锁：多个 cron 同时合并 epg_channels.json 时不丢数据。"""
    EPG_CHANNELS_LOCK.parent.mkdir(parents=True, exist_ok=True)
    fh = open(EPG_CHANNELS_LOCK, "a+b")
    try:
        if fcntl is not None:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
        elif msvcrt is not None:
            fh.seek(0, os.SEEK_END)
            if fh.tell() == 0:
                fh.write(b"\0")
                fh.flush()
            fh.seek(0)
            msvcrt.locking(fh.fileno(), msvcrt.LK_LOCK, 1)
        yield
    finally:
        try:
            if fcntl is not None:
                fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
            elif msvcrt is not None:
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
        finally:
            fh.close()


def merge_epg_channels(channels: Any, platform: str = "") -> dict:
    """把平台频道安全并入 epg_channels.json。

    - 读-改-写全程加锁，多个进程同时合并不会互相覆盖；
    - 只追加不存在的 name/tvg_id，已存在条目（包括用户 enabled:false）原样保留；
    - 新增条目默认 enabled=True。
    """
    if not isinstance(channels, list):
        return {"added": 0, "total": len(get_epg_channels())}

    p = normalize_platform(platform) if platform else ""
    with _epg_channels_lock():
        epg_channels = get_epg_channels()
        existing = set()
        for c in epg_channels:
            existing.add(str(c.get("tvg_id") or c.get("name") or ""))
            existing.add(str(c.get("name") or ""))
        added = 0
        updated = 0
        for ch in channels:
            if not isinstance(ch, dict) or ch.get("_disabled"):
                continue
            name = str(ch.get("name") or "").strip()
            tvg_id = str(ch.get("tvg_id") or name).strip()
            if not name:
                continue
            # 旧版本把 CCTV16 4K 存成了紧凑 tvg-id CCTV164K：
            # 如果新 tvg-id 带空格，先尝试把对应旧条目迁移过来。
            legacy_tvg = _re.sub(r"[\s\-_]", "", tvg_id)
            if legacy_tvg != tvg_id:
                refreshed = False
                for item in epg_channels:
                    item_tvg = str(item.get("tvg_id") or item.get("name") or "")
                    item_name = str(item.get("name") or "")
                    if item_tvg == legacy_tvg and item_name in (legacy_tvg, name):
                        item["tvg_id"] = tvg_id
                        item["name"] = name
                        item["tvg_name"] = name
                        updated += 1
                        refreshed = True
                        break
                if refreshed:
                    existing.update((name, tvg_id))
                    continue
            if name in existing or tvg_id in existing:
                # 旧版本可能把 CCTV16 4K 压成了 CCTV164K：如果现有条目的
                # 显示名和 tvg_id 相同，说明是旧压缩名，按新显示名刷新；
                # 用户自定义的显示名（name != tvg_id）不动。
                for item in epg_channels:
                    item_tvg = str(item.get("tvg_id") or item.get("name") or "")
                    item_name = str(item.get("name") or "")
                    if item_tvg == tvg_id and item_name == item_tvg and item_name != name:
                        item["name"] = name
                        item["tvg_name"] = name
                        updated += 1
                continue
            epg_channels.append({
                "name": name, "tvg_id": tvg_id, "tvg_name": name,
                "logic_id": str(uuid.uuid4()), "enabled": True,
                "sort_order": len(epg_channels),
                "source_type": p or "platform",
                "source_remark": f"{platform_label(p)}自动并入" if p else "自动并入",
            })
            existing.update((name, tvg_id))
            added += 1
        if added or updated:
            save_epg_channels(epg_channels)
        return {"added": added, "updated": updated, "total": len(epg_channels)}


def merge_telecom_channels_into_epg(channels: Any, platform: str = "") -> dict:
    """兼容旧调用名。"""
    return merge_epg_channels(channels, platform)


# ════════════════════════════════════════════════════════════════
# JSON 读写工具
# ════════════════════════════════════════════════════════════════

def _load_json(path: Path, default: Any = None) -> Any:
    if default is None:
        default = {}
    try:
        if path.exists() and path.stat().st_size > 0:
            with open(path, "r", encoding="utf-8-sig") as f:
                return json.load(f)
    except (json.JSONDecodeError, OSError) as e:
        print(f"[config] 加载 {path.name} 失败: {e}")
    return copy.deepcopy(default)


def _load_app() -> dict:
    data = _load_json(APP_CONFIG_FILE, None)
    if not isinstance(data, dict):
        try:
            migrate_to_app_config()
        except Exception as e:
            print(f"[config] 迁移配置失败: {e}")
        data = _load_json(APP_CONFIG_FILE, {})
    return data if isinstance(data, dict) else {}


def _save_json(path: Path, data: Any) -> bool:
    tmp = path.with_name(path.name + ".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        content = json.dumps(data, ensure_ascii=False, indent=2).replace("\r\n", "\n")
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
        os.replace(tmp, path)
        return True
    except (OSError, TypeError, ValueError) as e:
        print(f"[config] 保存 {path.name} 失败: {e}")
        try:
            if tmp.exists(): tmp.unlink()
        except OSError: pass
        return False


def get_channels() -> list:
    data = _load_json(CHANNELS_FILE, {"channels": []})
    channels = data.get("channels", []) if isinstance(data, dict) else []
    return channels if isinstance(channels, list) else []


def save_channels(channels: Any) -> bool:
    if not isinstance(channels, list): return False
    return _save_json(CHANNELS_FILE, {"channels": channels})


# ════════════════════════════════════════════════════════════════
# 外部 EPG 源
# ════════════════════════════════════════════════════════════════

def get_epg_sources() -> list:
    data = _load_app()
    sources = data.get("epg_sources") if isinstance(data, dict) else None
    
    if sources is None:
        return copy.deepcopy(DEFAULT_EPG_SOURCES)
    if not isinstance(sources, list):
        return []
    return sources

def save_epg_sources(sources: Any) -> bool:
    if not isinstance(sources, list): return False
    data = _load_app()
    if not isinstance(data, dict):
        data = copy.deepcopy(DEFAULT_SETTINGS)
    data["epg_sources"] = sources
    data.setdefault("config_version", 2)
    return _save_json(APP_CONFIG_FILE, data)


# ════════════════════════════════════════════════════════════════
# EPG 提取记录
# ════════════════════════════════════════════════════════════════

def get_epg_extracts() -> list:
    data = _load_json(EPG_EXTRACT_FILE, {"extracts": []})
    extracts = data.get("extracts", []) if isinstance(data, dict) else []
    return extracts if isinstance(extracts, list) else []

def save_epg_extracts(extracts: Any) -> bool:
    if not isinstance(extracts, list): return False
    return _save_json(EPG_EXTRACT_FILE, {"extracts": extracts})


# ════════════════════════════════════════════════════════════════
# 设置合并与管理
# ════════════════════════════════════════════════════════════════

def _deep_merge_telecom(base: dict, override: Any) -> dict:
    if not isinstance(override, dict):
        return copy.deepcopy(base)
    merged = copy.deepcopy(base)
    for k, v in override.items():
        merged[k] = v
    return merged

# ★ 把 mobile 加入深合并段，防止被覆盖
_DEEP_MERGE_SECTIONS = ("telecom_huawei", "telecom_zte", "mobile")

def get_settings() -> dict:
    data = _load_app()
    if not isinstance(data, dict):
        data = {}
    # 兼容旧配置：telecom -> telecom_huawei
    if "telecom_huawei" not in data and isinstance(data.get("telecom"), dict):
        data = dict(data)
        data["telecom_huawei"] = data["telecom"]
    merged = copy.deepcopy(DEFAULT_SETTINGS)
    for k, v in data.items():
        if k in ("epg_sources", "config_version", "telecom"):
            continue
        if k in _DEEP_MERGE_SECTIONS:
            merged[k] = _deep_merge_telecom(merged.get(k, {}), v)
        else:
            merged[k] = v
    return merged

def save_settings(settings: Any) -> bool:
    if not isinstance(settings, dict): return False
    current = _load_app()
    if not isinstance(current, dict): current = {}

    merged = copy.deepcopy(DEFAULT_SETTINGS)
    for k, v in current.items():
        if k in ("epg_sources", "config_version", "telecom"): continue
        if k in _DEEP_MERGE_SECTIONS:
            merged[k] = _deep_merge_telecom(merged.get(k, {}), v)
        else:
            merged[k] = v

    for k, v in settings.items():
        if k in ("epg_sources", "config_version", "telecom"): continue
        if k in _DEEP_MERGE_SECTIONS:
            merged[k] = _deep_merge_telecom(merged.get(k, {}), v)
        else:
            merged[k] = v

    if isinstance(current.get("epg_sources"), list):
        merged["epg_sources"] = current["epg_sources"]
    else:
        merged["epg_sources"] = copy.deepcopy(DEFAULT_EPG_SOURCES)
        
    merged["config_version"] = 2
    return _save_json(APP_CONFIG_FILE, merged)


# ════════════════════════════════════════════════════════════════
# EPG 频道管理
# ════════════════════════════════════════════════════════════════

def get_epg_channels() -> list:
    data = _load_json(EPG_CHANNELS_FILE, {"channels": []})
    channels = data.get("channels", []) if isinstance(data, dict) else []
    return channels if isinstance(channels, list) else []

def save_epg_channels(channels: Any) -> bool:
    if not isinstance(channels, list): return False
    return _save_json(EPG_CHANNELS_FILE, {"channels": channels})

def get_external_channels() -> list:
    data = _load_json(EXTERNAL_CHANNELS_FILE, {"channels": []})
    channels = data.get("channels", []) if isinstance(data, dict) else []
    return channels if isinstance(channels, list) else []

def save_external_channels(channels: Any) -> bool:
    if not isinstance(channels, list): return False
    return _save_json(EXTERNAL_CHANNELS_FILE, {"channels": channels})


# ════════════════════════════════════════════════════════════════
# 平台配置获取
# ════════════════════════════════════════════════════════════════

def normalize_platform(platform: Any = "") -> str:
    p = str(platform or "").strip().lower()
    return p if p in PLATFORM_LABEL else DEFAULT_PLATFORM

def get_active_platform() -> str:
    data = _load_app()
    if not isinstance(data, dict):
        return DEFAULT_PLATFORM
    # 兼容旧配置：telecom -> telecom_huawei
    telecom = data.get("telecom_huawei") or data.get("telecom")
    if not isinstance(telecom, dict):
        return DEFAULT_PLATFORM
    return normalize_platform(telecom.get("platform"))

def set_active_platform(platform: Any) -> bool:
    p = str(platform or "").strip().lower()
    if p not in PLATFORM_LABEL: return False
    settings = get_settings()
    telecom = settings.get("telecom_huawei")
    if not isinstance(telecom, dict):
        telecom = copy.deepcopy(DEFAULT_SETTINGS["telecom_huawei"])
    telecom["platform"] = p
    settings["telecom_huawei"] = telecom
    return save_settings(settings)

def platform_label(platform: Any = "") -> str:
    return PLATFORM_LABEL.get(normalize_platform(platform), "")

def platform_epg_suffix(platform: Any = "") -> str:
    return PLATFORM_EPG_SUFFIX[normalize_platform(platform)]

def platform_xml_name(platform: Any = "") -> str:
    return PLATFORM_XML_NAME[normalize_platform(platform)]

def get_platform_config(platform: Any = "") -> dict:
    p = normalize_platform(platform)
    section = PLATFORM_CONFIG_KEY[p]
    settings = get_settings()
    cfg = settings.get(section, {})
    if not isinstance(cfg, dict): cfg = {}
    defaults = copy.deepcopy(DEFAULT_SETTINGS.get(section, {}))
    for k, v in defaults.items():
        cfg.setdefault(k, v)
    return cfg

def save_platform_config(platform: Any, config_data: Any) -> bool:
    p = normalize_platform(platform)
    if not isinstance(config_data, dict): return False
    section = PLATFORM_CONFIG_KEY[p]
    settings = get_settings()
    settings[section] = copy.deepcopy(config_data)
    if p == "huawei":
        settings[section]["platform"] = get_active_platform()
    return save_settings(settings)

def platform_channels_file(platform: Any = "") -> Path:
    return PLATFORM_CHANNELS_FILE[normalize_platform(platform)]

def get_platform_channels(platform: Any = "") -> dict:
    path = platform_channels_file(platform)
    data = _load_json(path, {"channels": [], "updated": ""})
    if not isinstance(data, dict):
        return {"channels": [], "updated": ""}
    channels = data.get("channels", [])
    if not isinstance(channels, list): channels = []
    return {"channels": channels, "updated": data.get("updated", "") or ""}

def save_platform_channels(platform: Any, channels: Any, updated: Optional[str] = None) -> bool:
    if not isinstance(channels, list): return False
    return _save_json(platform_channels_file(platform), {
        "channels": channels,
        "updated": updated or _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    })

# 兼容性快捷函数
def get_telecom_channels() -> dict: return get_platform_channels("huawei")
def save_telecom_channels(channels: list) -> bool: return save_platform_channels("huawei", channels)
def get_zte_channels() -> dict: return get_platform_channels("zte")
def save_zte_channels(channels: list) -> bool: return save_platform_channels("zte", channels)


# ════════════════════════════════════════════════════════════════
# FCC 预设和分组规则（略，保持原样）
# ════════════════════════════════════════════════════════════════

def get_fcc_presets() -> dict:
    defaults = copy.deepcopy(_DEFAULT_FCC_PRESETS)
    data = _load_json(FCC_PRESETS_FILE, defaults)
    return data if isinstance(data, dict) else defaults

def save_fcc_presets(data: Any) -> bool:
    return _save_json(FCC_PRESETS_FILE, data) if isinstance(data, dict) else False

def get_group_rules() -> dict:
    defaults = copy.deepcopy(_DEFAULT_GROUP_RULES)
    data = _load_json(GROUP_RULES_FILE, defaults)
    return data if isinstance(data, dict) else defaults

def save_group_rules(data: Any) -> bool:
    return _save_json(GROUP_RULES_FILE, data) if isinstance(data, dict) else False


# ════════════════════════════════════════════════════════════════
# 频道同频别名（Web 可增删，存 channel_aliases.json）
# ════════════════════════════════════════════════════════════════

_channel_aliases_cache = None

def get_channel_aliases() -> dict:
    global _channel_aliases_cache
    if _channel_aliases_cache is None:
        data = _load_json(CHANNEL_ALIASES_FILE, copy.deepcopy(_DEFAULT_CHANNEL_ALIASES))
        if not isinstance(data, dict):
            data = copy.deepcopy(_DEFAULT_CHANNEL_ALIASES)
        _channel_aliases_cache = data
    return copy.deepcopy(_channel_aliases_cache)

def save_channel_aliases(data: Any) -> bool:
    global _channel_aliases_cache
    if not isinstance(data, dict):
        return False
    ok = _save_json(CHANNEL_ALIASES_FILE, data)
    if ok:
        _channel_aliases_cache = copy.deepcopy(data)
    return ok


# ════════════════════════════════════════════════════════════════
# 通用配置段读写（供 CLI `epgserver config get/set` 使用）
# ════════════════════════════════════════════════════════════════

def get_config_section(section: str):
    if section == "aliases":
        return get_channel_aliases()
    if section == "sources":
        return get_epg_sources()
    if section == "groups":
        return get_group_rules()
    if section == "fcc":
        return get_fcc_presets()
    if section == "platform":
        return {"platform": get_active_platform()}
    if section.startswith("settings-"):
        return get_platform_config(section[len("settings-"):])
    raise ValueError(f"unknown section: {section}")

def save_config_section(section: str, data: Any) -> bool:
    if section == "aliases":
        return save_channel_aliases(data)
    if section == "sources":
        return save_epg_sources(data)
    if section == "groups":
        return save_group_rules(data)
    if section == "fcc":
        return save_fcc_presets(data)
    if section == "platform":
        return set_active_platform((data or {}).get("platform"))
    if section.startswith("settings-"):
        return save_platform_config(section[len("settings-"):], data)
    return False


# ════════════════════════════════════════════════════════════════
# 迁移与清理
# ════════════════════════════════════════════════════════════════

def migrate_to_app_config() -> dict:
    try:
        if APP_CONFIG_FILE.exists() and APP_CONFIG_FILE.stat().st_size > 0:
            return {"migrated": False, "path": str(APP_CONFIG_FILE)}
    except OSError:
        pass

    merged = copy.deepcopy(DEFAULT_SETTINGS)
    merged["config_version"] = 2
    merged["epg_sources"] = copy.deepcopy(DEFAULT_EPG_SOURCES)

    ok = _save_json(APP_CONFIG_FILE, merged)
    return {"migrated": ok, "path": str(APP_CONFIG_FILE)}

def migrate_legacy_config_key() -> bool:
    """把旧配置里的 telecom 段迁移为 telecom_huawei。"""
    data = _load_json(APP_CONFIG_FILE, None)
    if not isinstance(data, dict):
        return False
    if "telecom_huawei" in data or not isinstance(data.get("telecom"), dict):
        return False
    data = dict(data)
    data["telecom_huawei"] = data.pop("telecom")
    data.setdefault("config_version", 2)
    return _save_json(APP_CONFIG_FILE, data)

_EPG_NAME_SAFE = _re.compile(r'[^A-Za-z0-9_.-]')

def get_epg_filename() -> str:
    try:
        settings = get_settings()
        # 兼容旧配置：telecom -> telecom_huawei
        telecom = settings.get("telecom_huawei") or settings.get("telecom") or {}
        raw = str(telecom.get("epgname", "") or "").strip()
    except Exception:
        raw = ""
    if not raw: return "epg.xml"
    raw = raw.replace("\\", "/").rsplit("/", 1)[-1]
    if raw.lower().endswith(".gz"): raw = raw[:-3]
    safe = _EPG_NAME_SAFE.sub("", raw).strip(". ")
    if not safe: return "epg.xml"
    if not safe.lower().endswith(".xml"): safe += ".xml"
    return safe[:80]

def get_epg_path() -> Path:
    return XML_DIR / get_epg_filename()

_EPG_XML_KEEP_EXTRA = {
    "epg_telecom.xml", "epg_telecom.xml.gz",
    "epg_zte.xml", "epg_zte.xml.gz",
    "epg_yd.xml", "epg_yd.xml.gz",
}

def cleanup_old_epg_files(keep_names=None) -> list:
    if keep_names is None:
        epg_name = get_epg_filename()
        keep_names = {epg_name, epg_name + ".gz"} | _EPG_XML_KEEP_EXTRA

    removed = []
    for pattern in ("*.xml", "*.xml.gz"):
        for f in XML_DIR.glob(pattern):
            if f.name in keep_names or f.name.endswith(".tmp"):
                continue
            try:
                f.unlink()
                removed.append(f.name)
            except OSError:
                pass
    return removed

# 模块加载时执行一次
migrate_to_app_config()
migrate_legacy_config_key()
