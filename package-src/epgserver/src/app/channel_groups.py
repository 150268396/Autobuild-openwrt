# -*- coding: utf-8 -*-
"""频道名归一化 + 分组推断（纯粹字典映射版）"""
import re
from typing import Any
from .config import get_channel_aliases

# 无效频道关键词（大小写不敏感）
_INVALID_KEYWORDS = ("画中画", "单音轨", "pip")


def _strip_channel_suffix(name: str) -> str:
    """只去掉结尾的 UHD/FHD/高清/HD，保留频道名里的空格和中划线。"""
    s = str(name or "").strip()
    for suffix in ("UHD", "FHD", "高清", "HD"):
        if s.upper().endswith(suffix.upper()):
            s = s[: -len(suffix)].rstrip()
    return s.strip()


def clean_channel_name(name: str) -> str:
    """用于匹配别名/生成 tvg-id 的紧凑名字：去后缀、去中划线、去空格。"""
    return _strip_channel_suffix(name).replace("-", "").replace(" ", "").strip()


def normalize_channel_name(name: str):
    """返回 (显示名, tvg-id)。

    - 显示名尽量保留原始空格和中划线（例如 CCTV16 4K 不会被压成 CCTV164K）；
    - 普通频道的 tvg-id 使用去掉空格/中划线后的紧凑名字；
    - 以 4K 结尾的频道，tvg-id 也保留原始写法（如 CCTV16 4K），便于播放器按原名匹配；
    - 命中 channel_aliases.py 的频道仍使用映射表里的统一显示名。
    """
    raw = str(name or "").strip()
    cleaned = clean_channel_name(raw)

    # 命中独立配置文件中的映射表：返回统一的 ID
    aliases = get_channel_aliases()
    if cleaned in aliases:
        info = aliases[cleaned]
        return info["name"], info["tvg_id"]

    display = _strip_channel_suffix(raw) or cleaned
    # 4K 频道保留空格（CCTV16 4K），其他频道继续用紧凑 id（CCTV1）
    if re.search(r'(?i)(?:^|[\s\-_])4K$', display):
        tvg_id = display
    else:
        tvg_id = cleaned
    return display, tvg_id


def is_invalid_channel_name(name: str) -> bool:
    return "画中画" in name or "单音轨" in name or "pip" in str(name).lower()


def guess_group(name: str) -> str:
    """默认的智能猜测兜底。"""
    if "CCTV" in name or "CGTN" in name: return "央视频道"
    if any(x in name for x in ("卫视", "凤凰", "教育", "CETV", "卡通", "少儿")): return "卫视频道"
    if "SCTV" in name or "四川" in name: return "省内频道"
    if any(x in name for x in ("泸州", "宜宾", "内江", "雅安", "攀枝花", "自贡", "眉山", "凉山", "彝语", "德阳", "CDTV", "广元", "乐山", "成都", "绵阳")):
        return "地市频道"
    return "其他频道"


def apply_group_rules(name: str, group_rules: Any) -> str:
    """根据『合并文件-分组规则』计算最终的分组。"""
    if not isinstance(group_rules, dict) or not group_rules.get("rules"):
        return guess_group(name)
    rules = sorted([r for r in group_rules["rules"] if r.get("enabled", True)], key=lambda r: r.get("priority", 999))
    default_g = (group_rules.get("default_group") or "").strip()
    for rule in rules:
        gname = (rule.get("name") or "").strip()
        if not gname: continue
        mt = rule.get("match_type", "keyword")
        if mt == "keyword":
            if any(kw in name for kw in (rule.get("keywords") or [])): return gname
        elif mt == "channels":
            if name in (rule.get("channels") or []): return gname
    return default_g or guess_group(name)