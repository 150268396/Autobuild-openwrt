"""XML 生成模块 - 构建酷9兼容的 EPG XML (保留别名全量合并终极版)"""
import datetime
import glob
import gzip
import io
import json
import os
import re
import time
import uuid 
from typing import Callable, Optional

from . import config
from . import epg_parser
from .channel_groups import normalize_channel_name

_ILLEGAL_XML_CHARS = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f]')

def _candidate_json_paths(name: str, suffix: str, date_str: str) -> list:
    safe = config.safe_filename(name)
    primary = config.JSON_DIR / f"{safe}{suffix}_{date_str}.json"
    candidates = [primary]
    if safe != name:
        try:
            base = config.JSON_DIR.resolve()
            raw = (config.JSON_DIR / f"{name}{suffix}_{date_str}.json").resolve()
            raw.relative_to(base)
            candidates.append(raw)
        except (ValueError, OSError): pass
    
    clean_name, _ = normalize_channel_name(name)
    if clean_name and clean_name != name:
        safe_clean = config.safe_filename(clean_name)
        candidates.append(config.JSON_DIR / f"{safe_clean}{suffix}_{date_str}.json")

    return candidates

def _find_json_path(name: str, suffix: str, date_str: str):
    candidates = _candidate_json_paths(name, suffix, date_str)
    for p in candidates:
        if p.exists(): return p
    return candidates[0]


def _find_external_json(name: str, date_str: str):
    """外部源文件名带 _ext_<source>_<日期> 后缀，按前缀匹配。"""
    safe = config.safe_filename(name)
    pattern = f"{glob.escape(safe)}_ext_*_{date_str}.json"
    for p in sorted(config.JSON_DIR.glob(pattern)):
        return p
    return None

def _get_fallback_name(name: str) -> str:
    # 长后缀优先；不含 4K
    suffixes = ("UHD", "FHD", "高清", "HD")
    base = name
    for sfx in suffixes:
        if base.upper().endswith(sfx.upper()):
            base = base[:-len(sfx)].rstrip(" -/").strip()
            break
    return base

def _escape_xml(text: str) -> str:
    text = _ILLEGAL_XML_CHARS.sub("", str(text or ""))
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;").replace("'", "&apos;")
    return text

def build_xml(log_callback: Optional[Callable] = None, platform: Optional[str] = None,
              all_sources: bool = False) -> dict:
    """生成主 epg.xml。

    - platform=None, all_sources=False：只按 epg_channels.json（主 EPG 频道管理列表）生成；
    - platform=huawei/zte/yd：该平台 + 移动（若启用）+ epg_channels；
    - all_sources=True / platform="all"：华为 + 中兴 + 移动 + 外部 EPG 频道 + epg_channels。
    """
    result = {"success": False, "path": "", "channel_count": 0, "programme_count": 0, "error": ""}
    try:
        _start = time.time()
        if platform == "all":
            all_sources = True
            platform = None
        list_mode = platform is None and not all_sources
        active = config.normalize_platform(platform or config.get_active_platform())
        epg_suffix = config.platform_epg_suffix(active)
        yd_enabled = active == "yd" or bool(config.get_platform_config("yd").get("enabled"))
        epg_name = config.get_epg_filename()

        if all_sources:
            mode_label = "全部频道"
        elif list_mode:
            mode_label = "主 EPG 频道管理列表"
        else:
            mode_label = config.platform_label(active)
        if log_callback: log_callback(f"[合并] 开始生成 XML（{mode_label}，文件名: {epg_name}）...")

        # ================= 1. 收集所有频道及别名 =================
        merged_channels = {}

        def add_channel(raw_name, tvg_id=None, tvg_name=None):
            raw_name = str(raw_name or "").strip()
            if not raw_name: return
            target_name = tvg_id or raw_name
            _, std_id = normalize_channel_name(target_name)
            final_tvg_id = std_id if std_id else raw_name

            if final_tvg_id not in merged_channels:
                merged_channels[final_tvg_id] = {
                    "tvg_id": final_tvg_id,
                    "aliases": []
                }
            aliases = merged_channels[final_tvg_id]["aliases"]
            if raw_name not in aliases:
                aliases.append(raw_name)
            if final_tvg_id not in aliases:
                aliases.append(final_tvg_id)
            if tvg_name:
                for a in re.split(r'[,，|/]', str(tvg_name)):
                    a = a.strip()
                    if a and a not in aliases:
                        aliases.append(a)

        # 1.1 用户维护的主 EPG 频道列表：所有模式都优先合并
        epg_channels = config.get_epg_channels()
        for ch in epg_channels:
            if ch.get("enabled", True):
                add_channel(ch.get("name"), ch.get("tvg_id"), ch.get("tvg_name"))

        if all_sources:
            # 1.2 全部模式：华为 + 中兴 + 移动 + 外部 EPG 频道
            for p in ("huawei", "zte", "yd"):
                for ch in config.get_platform_channels(p).get("channels", []):
                    if not ch.get("_disabled"):
                        add_channel(ch.get("name"), ch.get("tvg_id"))
            for ch in config.get_external_channels():
                if ch.get("enabled", True) and not ch.get("_disabled"):
                    add_channel(ch.get("name"), ch.get("tvg_id"), ch.get("tvg_name"))
        elif not list_mode:
            # 1.3 单平台模式：当前平台 + 移动（若启用）
            for ch in config.get_platform_channels(active).get("channels", []):
                if not ch.get("_disabled"):
                    add_channel(ch.get("name"), ch.get("tvg_id"))
            if active != "yd" and yd_enabled:
                for ch in config.get_platform_channels("yd").get("channels", []):
                    if not ch.get("_disabled"):
                        add_channel(ch.get("name"), ch.get("tvg_id"))

        # 候选后缀优先级
        if all_sources or list_mode:
            suffixes = [config.TELECOM_EPG_SUFFIX, config.ZTE_EPG_SUFFIX,
                        config.YD_EPG_SUFFIX, ""]
        else:
            suffixes = [epg_suffix]
            if yd_enabled and config.YD_EPG_SUFFIX not in suffixes:
                suffixes.append(config.YD_EPG_SUFFIX)
            suffixes.append("")
        # 去重且保持顺序；无后缀放最后作为旧文件兜底
        suffixes = list(dict.fromkeys(suffixes))
        has_no_suffix = "" in suffixes
        suffixes = [s for s in suffixes if s]

        # ================= 2. 生成 XML =================
        today = datetime.date.today()
        date_range = [today + datetime.timedelta(days=i) for i in range(-6, 3)]

        lines = ['<?xml version="1.0" encoding="UTF-8"?>',
                 '<tv generator-info-name="iptv-server EPG" generator-info-url="" source-info-name="自建EPG">']
        prog_lines = []   # XMLTV DTD 要求所有 <channel> 在 <programme> 之前，分两遍输出

        channel_count = 0
        programme_count = 0
        
        sorted_channels = list(merged_channels.values())
        def sort_key(c):
            for idx, ech in enumerate(epg_channels):
                if ech.get("tvg_id") == c["tvg_id"] or ech.get("name") == c["tvg_id"]:
                    return idx
            return 9999
        sorted_channels.sort(key=sort_key)

        total_epg = len(sorted_channels)
        if log_callback: log_callback(f"[合并] 共发现 {total_epg} 个频道，准备组装节目单...")

        for idx, ch in enumerate(sorted_channels, 1):
            tvg_id = ch["tvg_id"]
            aliases = ch["aliases"]

            lines.append(f' <channel id="{_escape_xml(tvg_id)}">')
            # ★ 将所有别名都作为 <display-name> 输出
            for dn in aliases:
                lines.append(f'  <display-name lang="zh">{_escape_xml(dn)}</display-name>')
            lines.append(' </channel>')
            channel_count += 1

            # 用主 tvg_id 或第一个别名去找 JSON 文件
            search_names = [tvg_id] + aliases

            for d in date_range:
                date_str = d.strftime("%Y%m%d")
                candidates = []

                # 尝试用所有可能的名字去找文件；同一名字下按后缀优先级收集
                for n in search_names:
                    for suffix in suffixes:
                        p = _find_json_path(n, suffix, date_str)
                        if p.exists() and p not in candidates:
                            candidates.append(p)
                    if not candidates:
                        p = _find_external_json(n, date_str)
                        if p is not None:
                            candidates.append(p)
                    if not candidates and has_no_suffix:
                        p = _find_json_path(n, "", date_str)
                        if p.exists() and p not in candidates:
                            candidates.append(p)
                    if candidates:
                        break

                if not candidates:
                    fallback_name = _get_fallback_name(tvg_id)
                    if fallback_name and fallback_name != tvg_id:
                        for suffix in suffixes:
                            p = _find_json_path(fallback_name, suffix, date_str)
                            if p.exists() and p not in candidates:
                                candidates.append(p)
                        if not candidates:
                            p = _find_external_json(fallback_name, date_str)
                            if p is not None:
                                candidates.append(p)
                        if not candidates and has_no_suffix:
                            p = _find_json_path(fallback_name, "", date_str)
                            if p.exists() and p not in candidates:
                                candidates.append(p)

                prog_list = []
                for json_path in candidates:
                    try:
                        with open(json_path, "r", encoding="utf-8") as f:
                            data = json.load(f)
                        prog_list = data.get("schedules", []) or data.get("programmes", [])
                        if prog_list:
                            break
                    except Exception as e:
                        if log_callback: log_callback(f"[XML] 解析 {json_path.name} 失败: {e}")

                for prog in prog_list:
                    title = str(prog.get("title", "") or "").strip()
                    if not title or title == "暂无节目单": continue
                    start_time = prog.get("starttime", "") or prog.get("start", "")
                    end_time = prog.get("endtime", "") or prog.get("stop", "")
                    prog_lines.append(f' <programme channel="{_escape_xml(tvg_id)}" start="{epg_parser.format_xmltv_time(start_time)}" stop="{epg_parser.format_xmltv_time(end_time)}">')
                    prog_lines.append(f'  <title lang="zh">{_escape_xml(title)}</title>')
                    desc = str(prog.get("desc", "") or "").strip()
                    if desc: prog_lines.append(f'  <desc lang="zh">{_escape_xml(desc)}</desc>')
                    prog_lines.append(' </programme>')
                    programme_count += 1

        lines.extend(prog_lines)
        lines.append('</tv>')

        xml_content = "\n".join(lines) + "\n"
        xml_path = config.XML_DIR / epg_name
        gz_path = config.XML_DIR / f"{epg_name}.gz"
        _tmp_id = uuid.uuid4().hex[:8]
        tmp_xml = config.XML_DIR / f"{epg_name}.{_tmp_id}.tmp"
        tmp_gz = config.XML_DIR / f"{epg_name}.gz.{_tmp_id}.tmp"

        with open(tmp_xml, "w", encoding="utf-8", newline="\n") as f: f.write(xml_content)
        gz_buf = io.BytesIO()
        with gzip.GzipFile(fileobj=gz_buf, mode="wb", mtime=0) as gz: gz.write(xml_content.encode("utf-8"))
        tmp_gz.write_bytes(gz_buf.getvalue())

        os.replace(str(tmp_xml), str(xml_path))
        os.replace(str(tmp_gz), str(gz_path))

        for tmp in (tmp_xml, tmp_gz):
            try:
                if tmp.exists(): tmp.unlink()
            except OSError: pass

        try:
            removed = config.cleanup_old_epg_files()
            if removed and log_callback: log_callback(f"[XML] 已清理旧 EPG 文件: {', '.join(removed)}")
        except Exception as e:
            if log_callback: log_callback(f"[XML] 清理旧文件失败: {e}")

        result.update({"success": True, "path": str(xml_path), "channel_count": channel_count, "programme_count": programme_count})
        if log_callback: log_callback(f"[合并] 完成: {channel_count} 频道, {programme_count} 节目, 耗时 {int(time.time() - _start)}秒 → {epg_name}")

    except Exception as e:
        result["error"] = str(e)
    return result


def build_telecom_xml(log_callback: Optional[Callable] = None, platform: Optional[str] = None) -> dict:
    result = {"success": False, "path": "", "channel_count": 0, "programme_count": 0, "error": ""}
    try:
        active = config.normalize_platform(platform or config.get_active_platform())
        epg_suffix = config.platform_epg_suffix(active)
        xml_name = config.platform_xml_name(active)
        channels = config.get_platform_channels(active).get("channels", [])
        if not channels:
            result["error"] = f"没有{config.platform_label(active)}的频道数据"
            return result

        date_range = [datetime.date.today() + datetime.timedelta(days=i) for i in range(-6, 3)]
        lines = ['<?xml version="1.0" encoding="UTF-8"?>', f'<tv generator-info-name="iptv-server {config.platform_label(active)}EPG" source-info-name="电信IPTV">']
        prog_lines = []
        channel_count = 0
        programme_count = 0
        added = set()

        for ch in channels:
            if ch.get("_disabled"):
                continue
            name = str(ch.get("name", "") or "").strip()
            tvg_id = str(ch.get("tvg_id", "") or "").strip() or name
            if not name or tvg_id in added: continue
            added.add(tvg_id)

            lines.append(f' <channel id="{_escape_xml(tvg_id)}">')
            for dn in re.split(r'[,，|/]', name):
                if dn.strip(): lines.append(f'  <display-name lang="zh">{_escape_xml(dn.strip())}</display-name>')
            lines.append(' </channel>')
            channel_count += 1

            for d in date_range:
                date_str = d.strftime("%Y%m%d")
                json_path = _find_json_path(name, epg_suffix, date_str)
                if not json_path.exists():
                    fallback_name = _get_fallback_name(name)
                    if fallback_name and fallback_name != name: json_path = _find_json_path(fallback_name, epg_suffix, date_str)

                if not json_path.exists(): continue
                try:
                    with open(json_path, "r", encoding="utf-8") as f: data = json.load(f)
                except Exception as e:
                    if log_callback: log_callback(f"[XML-电信] 解析 {json_path.name} 失败: {e}")
                    continue

                prog_list = data.get("programmes", []) or data.get("schedules", [])
                for prog in prog_list:
                    title = str(prog.get("title", "") or "").strip()
                    if not title or title == "暂无节目单": continue
                    start_time = prog.get("starttime", "") or prog.get("start", "")
                    end_time = prog.get("endtime", "") or prog.get("stop", "")
                    prog_lines.append(f' <programme channel="{_escape_xml(tvg_id)}" start="{epg_parser.format_xmltv_time(start_time)}" stop="{epg_parser.format_xmltv_time(end_time)}">')
                    prog_lines.append(f'  <title lang="zh">{_escape_xml(title)}</title>')
                    desc = str(prog.get("desc", "") or "").strip()
                    if desc: prog_lines.append(f'  <desc lang="zh">{_escape_xml(desc)}</desc>')
                    prog_lines.append(' </programme>')
                    programme_count += 1

        lines.extend(prog_lines)
        lines.append('</tv>')
        xml_content = "\n".join(lines) + "\n"

        xml_path = config.XML_DIR / xml_name
        _tmp_id = uuid.uuid4().hex[:8]
        tmp_xml = config.XML_DIR / f"{xml_name}.{_tmp_id}.tmp"
        tmp_gz = config.XML_DIR / f"{xml_name}.gz.{_tmp_id}.tmp"

        with open(tmp_xml, "w", encoding="utf-8", newline="\n") as f: f.write(xml_content)
        gz_buf = io.BytesIO()
        with gzip.GzipFile(fileobj=gz_buf, mode="wb", mtime=0) as gz: gz.write(xml_content.encode("utf-8"))
        tmp_gz.write_bytes(gz_buf.getvalue())

        os.replace(str(tmp_xml), str(xml_path))
        os.replace(str(tmp_gz), str(config.XML_DIR / (xml_name + ".gz")))

        for tmp in (tmp_xml, tmp_gz):
            try:
                if tmp.exists(): tmp.unlink()
            except OSError: pass

        result.update({"success": True, "path": str(xml_path), "channel_count": channel_count, "programme_count": programme_count})
        if log_callback: log_callback(f"[XML-{config.platform_label(active)}] 完成: {channel_count} 频道, {programme_count} 节目 → {xml_path.name}")
    except Exception as e:
        result["error"] = str(e)
    return result