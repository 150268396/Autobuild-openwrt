# -*- coding: utf-8 -*-
"""电信 EPG 抓取核心模块（华为平台 - OpenWrt 精简版）"""
import json
import os
import re
import time
from datetime import datetime
from typing import Any, Dict, List
from urllib.parse import urlparse, quote
from .m3u_handler import _sanitize_field

import requests

from . import config
from .channel_groups import (
    apply_group_rules as _apply_group_rules,
    is_invalid_channel_name as _is_invalid_channel_name,
    normalize_channel_name as _normalize_channel_name,
)
from .logger import logger
from .crypt_1 import PRPCrypt

def _mask(s: Any, keep: int = 3) -> str:
    s = str(s or "")
    if not s: return ""
    return s[:keep] + "*" * max(0, len(s) - keep)


# ════════════════════════════════════════════════════════════════
# 配置读写
# ════════════════════════════════════════════════════════════════

def get_telecom_config() -> Dict[str, Any]:
    return config.get_platform_config("huawei")

def save_telecom_config(config_data: Dict[str, Any]) -> bool:
    try:
        return config.save_platform_config("huawei", config_data)
    except Exception as e:
        logger.error(f"保存电信配置失败: {e}")
        return False


# ════════════════════════════════════════════════════════════════
# 认证
# ════════════════════════════════════════════════════════════════

def _auth_config_error(config_data: Dict[str, Any]) -> str:
    key = str(config_data.get("key", "") or "").strip()
    if bool(config_data.get("auth_require_key", False)) and not key:
        return "未配置加密 key（已勾选「必须用 key 生成 Authenticator」）"
    missing = []
    for label, field in (("UserID", "UserID"), ("mac", "mac"), ("STBID", "STBID")):
        if not config_data.get(field, ""): missing.append(label)
    if not key and not config_data.get("Authenticator", ""):
        missing.append("key 或 Authenticator")
    if missing: return "缺少必要配置项: " + ", ".join(missing)
    return ""


def telecom_auth(config_data: Dict[str, Any]) -> Dict[str, Any]:
    result = {"success": False, "message": "", "host": "", "cookies": {}, "user_token": "", "stbid": ""}
    err = _auth_config_error(config_data)
    if err:
        result["message"] = err
        return result

    key = str(config_data.get("key", "") or "").strip()
    user_id = config_data.get("UserID", "")
    mac = config_data.get("mac", "")
    stbid_config = config_data.get("STBID", "")
    ip = config_data.get("ip", "")
    auth_string = config_data.get("Authenticator", "")
    AuthenticationIP = config_data.get("AuthenticationIP", "http://182.138.3.142:8082")
    UserAgent = config_data.get("UserAgent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
    STBType, STBVersion = config_data.get("STBType", ""), config_data.get("STBVersion", "")
    templateName, areaId = config_data.get("templateName", ""), config_data.get("areaId", "")
    X_Requested_With = "com.huawei.iptv"

    logger.info(f"华为认证: UserID={_mask(user_id)} stbid={_mask(stbid_config)} mac={_mask(mac)}")

    for attempt in range(3):
        try:
            url = f"{AuthenticationIP}/EDS/jsp/AuthenticationURL?UserID={user_id}&Action=Login"
            headers = {"Accept": "text/html,*/*;q=0.8", "User-Agent": UserAgent, "X-Requested-With": X_Requested_With}
            response = requests.get(url, headers=headers, timeout=30)
            response.encoding = "utf-8"
            response.raise_for_status()
            host = urlparse(response.url).netloc

            auth_url = f"http://{host}/EPG/jsp/authLoginHWCTC.jsp"
            auth_headers = {
                "User-Agent": UserAgent, "Content-Type": "application/x-www-form-urlencoded",
                "Referer": f"http://{host}/EPG/jsp/AuthenticationURL?UserID={user_id}&Action=Login",
                "X-Requested-With": X_Requested_With,
            }
            auth_response = requests.post(auth_url, headers=auth_headers, data={"UserID": user_id, "VIP": ""}, timeout=30)
            auth_response.encoding = "utf-8"
            auth_response.raise_for_status()

            encrypt_match = re.search(r'var EncryptToken = "([^"]+)"', auth_response.text)
            if not encrypt_match: raise ValueError("无法找到EncryptToken")
            EncryptToken = encrypt_match.group(1)

            user_token_match = re.search(r'document\.authform\.userToken\.value = "([^"]+)"', auth_response.text)
            if not user_token_match: raise ValueError("无法找到userToken")
            userToken = user_token_match.group(1)

            if key:
                pc = PRPCrypt(key)
                auth_str = f"{key}${EncryptToken}${user_id}${stbid_config}${ip}${mac}$$CTC"
                Authenticator = pc.encrypt(auth_str)
            else:
                Authenticator = auth_string

            valid_url = f"http://{host}/EPG/jsp/ValidAuthenticationHWCTC.jsp"
            valid_headers = {
                "User-Agent": UserAgent, "Content-Type": "application/x-www-form-urlencoded",
                "Referer": f"http://{host}/EPG/jsp/authLoginHWCTC.jsp", "X-Requested-With": X_Requested_With,
            }
            valid_data = {
                "UserID": user_id, "Lang": "0", "SupportHD": "1", "NetUserID": "",
                "Authenticator": Authenticator, "STBType": STBType, "STBVersion": STBVersion,
                "conntype": "dhcp", "STBID": stbid_config, "templateName": templateName,
                "areaId": areaId, "userToken": userToken, "userGroupId": "1", "productPackageId": "",
                "mac": mac, "UserField": "", "SoftwareVersion": "", "IsSmartStb": "",
                "desktopId": "", "stbmaker": "", "XMPPCapability": "", "ChipID": "", "VIP": "",
            }
            valid_response = requests.post(valid_url, headers=valid_headers, data=valid_data, timeout=30)
            valid_response.encoding = "utf-8"
            valid_response.raise_for_status()

            cookies = valid_response.cookies
            user_token = stbid = None
            if valid_response.headers.get("Content-Type", "").startswith("text/html"):
                ut_match = re.search(r'name="UserToken"\s*value="([^"]+)"', valid_response.text)
                user_token = ut_match.group(1) if ut_match else None
                sb_match = re.search(r'name="stbid"\s*value="([^"]+)"', valid_response.text)
                stbid = sb_match.group(1) if sb_match else None

            result.update({
                "success": True, "message": "认证成功", "host": host,
                "cookies": {k: v for k, v in cookies.items()},
                "user_token": user_token or "", "stbid": stbid or "",
            })

            if key:
                try:
                    latest = get_telecom_config()
                    if latest.get("Authenticator") != Authenticator:
                        latest["Authenticator"] = Authenticator
                        save_telecom_config(latest)
                except Exception: pass

            return result

        except requests.exceptions.RequestException as e:
            logger.error(f"华为认证请求失败: {_mask(e, 200)}")
            if attempt < 2: time.sleep(2 ** attempt); continue
        except Exception as e:
            logger.error(f"华为认证异常: {_mask(e, 200)}")
            if attempt < 2: time.sleep(2 ** attempt); continue

    result["message"] = "认证失败，请检查配置和网络"
    return result


# ════════════════════════════════════════════════════════════════
# 获取频道列表
# ════════════════════════════════════════════════════════════════

def telecom_get_channels(host: str, cookies: dict, user_token: str, stbid: str, config_data: Dict[str, Any]) -> Dict[str, Any]:
    result = {"success": False, "channels": [], "message": ""}
    UserAgent = config_data.get("UserAgent", "Mozilla/5.0")
    user_id = config_data.get("UserID", "")

    try:
        channel_url = f"http://{host}/EPG/jsp/getchannellistHWCTC.jsp"
        channel_data = {"conntype": "dhcp", "UserToken": user_token, "tempKey": "", "stbid": stbid, "SupportHD": "1", "UserID": user_id, "Lang": "1"}
        headers = {"User-Agent": UserAgent, "Content-Type": "application/x-www-form-urlencoded", "Referer": f"http://{host}/EPG/jsp/ValidAuthenticationHWCTC.jsp", "X-Requested-With": "com.huawei.iptv"}
        
        response = requests.post(channel_url, headers=headers, cookies=cookies, data=channel_data, timeout=30)
        response.encoding = "utf-8"
        response.raise_for_status()

        if os.environ.get("TELECOM_DEBUG_DUMP") == "1":
            try:
                dump_path = "/tmp/getchannellistHWCTC.jsp"
                with open(dump_path, "w", encoding="utf-8") as f: f.write(response.text)
                logger.info(f"频道列表源文件已保存: {dump_path}")
            except Exception: pass

        pattern = re.compile(
            r'ChannelID\=\"(\d+)\",ChannelName\=\"(.+?)\",UserChannelID\=\"(\d+)\",'
            r'ChannelURL=\"igmp://(.+?)\".+?TimeShift\=\"(\d+)\",TimeShiftLength\=\"(\d+)\".+?,'
            r'TimeShiftURL\=\"(.+?)\".+?FCCEnable\=\"(\d+)\",ChannelFCCIP=\"(.*?)\",'
            r'ChannelFCCPort=\"(.*?)\",ChannelFECPort=\"(.*?)\"'
        )
        channels = pattern.findall(response.text)
        channels = [ch for ch in channels if not _is_invalid_channel_name(ch[1])]
        if not channels:
            result["message"] = ("未解析到频道：认证可能失效，或 getchannellistHWCTC.jsp 页面结构变化"
                                 "（可设 TELECOM_DEBUG_DUMP=1 保存原始页面排查）")
            return result

        formatted = []
        for ch in channels:
            display_name, tvg_id = _normalize_channel_name(ch[1])
            rtsp_raw = ch[6]
            if rtsp_raw:
                if ".smil?" in rtsp_raw: rtsp_raw = rtsp_raw.split(".smil?")[0] + ".smil"
                elif "?" in rtsp_raw: rtsp_raw = rtsp_raw.split("?")[0]

            formatted.append({
                "channel_id": ch[0], "name": display_name, "tvg_id": tvg_id,
                "user_channel_id": ch[2], "channel_url": ch[3],
                "timeshift": ch[4], "timeshift_length": ch[5], "rtsp_url": rtsp_raw,
                "fcc_enable": ch[7], "fcc_ip": ch[8], "fcc_port": ch[9], "fec_port": ch[10],
            })

        result["success"] = True
        result["channels"] = formatted
        result["message"] = f"成功获取 {len(formatted)} 个频道"
    except Exception as e:
        result["message"] = f"获取频道列表失败: {e}"
    return result


# ════════════════════════════════════════════════════════════════
# 下载单个频道的 EPG
# ════════════════════════════════════════════════════════════════

def telecom_download_epg(host, cookies, user_token, stbid, channel_id, channel_name, dates, config_data):
    result = {"success": False, "programs": [], "message": ""}
    try:
        epg_url = f"http://{host}/EPG/jsp/tools/aged/getTvodData.jsp?channelId={channel_id}"
        headers = {"User-Agent": config_data.get("UserAgent", "Mozilla/5.0"), "Content-Type": "application/x-www-form-urlencoded", "Referer": f"http://{host}/EPG/jsp/tools/aged/getTvodData.jsp", "X-Requested-With": "com.huawei.iptv"}
        data = {"conntype": "", "UserToken": user_token, "tempKey": "", "stbid": stbid, "SupportHD": "1", "UserID": config_data.get("UserID", ""), "Lang": "1"}
        
        resp = None
        for attempt in range(3):
            try:
                resp = requests.post(epg_url, headers=headers, cookies=cookies, data=data, timeout=30)
                resp.encoding = "utf-8"
                resp.raise_for_status()
                break
            except requests.exceptions.RequestException:
                if attempt < 2: time.sleep(2 ** attempt); continue
                raise

        if resp is None:
            result["message"] = "下载EPG失败: 重试耗尽"
            return result

        match = re.search(r'parent\.jsonBackLookStr\s*=\s*(\[.*?\]);', resp.text, re.DOTALL)
        if not match:
            result["message"] = "未找到EPG数据"
            return result

        epg_data = json.loads(match.group(1))
        if not isinstance(epg_data, list) or len(epg_data) < 2:
            result["message"] = "EPG数据格式错误"
            return result

        all_programs = []
        for programs in epg_data[1]:
            if not isinstance(programs, list): continue
            for p in programs:
                if not isinstance(p, dict): continue
                begin, end = p.get("beginTimeFormat", ""), p.get("endTimeFormat", "")
                if not begin or not end: continue
                name = str(p.get("programName", "未知节目")).replace("<", "《").replace(">", "》").replace("&", "&amp;")
                all_programs.append({"begin_time": begin, "end_time": end, "program_name": name})

        result["success"] = True
        result["programs"] = all_programs
        result["message"] = f"成功下载 {len(all_programs)} 条节目"
    except Exception as e:
        result["message"] = f"下载EPG失败: {e}"
    return result


def format_xmltv_time(dt_str: str) -> str:
    if not dt_str: return ""
    for fmt in ("%Y%m%d%H%M%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
        try: return datetime.strptime(dt_str, fmt).strftime("%Y%m%d%H%M%S") + " +0800"
        except ValueError: continue
    return dt_str


def append_r2h_token(url: str, token: str) -> str:
    token = str(token or "").strip()
    if not token or not url or "r2h-token=" in url: return url
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}r2h-token={quote(token, safe='')}"


# ════════════════════════════════════════════════════════════════
# 同步与输出
# ════════════════════════════════════════════════════════════════

def telecom_sync_to_server(epg_data, config_data):
    result = {"success": False, "message": "", "saved_files": 0}
    try:
        json_dir = config.JSON_DIR
        json_dir.mkdir(parents=True, exist_ok=True)
        saved = 0
        for ch in epg_data.get("channels", []):
            name, programs = ch.get("name", ""), ch.get("programs", [])
            if not programs or not name: continue

            date_progs = {}
            for p in programs:
                begin = format_xmltv_time(p.get("begin_time", ""))
                if len(begin) < 8: continue
                date_progs.setdefault(begin[:8], []).append({
                    "name": name, "start": begin,
                    "stop": format_xmltv_time(p.get("end_time", "")),
                    "title": p.get("program_name", ""), "desc": "",
                })

            safe = config.safe_filename(name)
            for date_str, progs in date_progs.items():
                fname = f"{safe}{config.TELECOM_EPG_SUFFIX}_{date_str}.json"
                path = json_dir / fname
                tmp = path.with_name(path.name + ".tmp")
                tmp.write_text(json.dumps({"programmes": progs, "source": "telecom"}, ensure_ascii=False, indent=2), encoding="utf-8")
                tmp.replace(path)
                saved += 1

        result.update({"success": True, "message": f"成功同步 {saved} 个电信EPG文件", "saved_files": saved})
    except Exception as e:
        result["message"] = f"同步失败: {e}"
    return result


def generate_sctv_files(channels, config_data):
    result = {"success": False, "txt_path": "", "m3u_path": "", "message": ""}
    try:
        m3u_dir = config.M3U_DIR
        m3u_dir.mkdir(parents=True, exist_ok=True)
        RTP = config_data.get("RTP2HTTPD", "").rstrip("/")
        epg_server_url = str(config_data.get("epg_server_url", "") or "").rstrip("/")
        epgname = str(config_data.get("epgname", "") or "epg.xml").lstrip("/")
        logo_url = (config_data.get("logo_url") or epg_server_url).rstrip("/")
        r2h_token = str(config_data.get("r2h_token", "") or "").strip()
        enable_group = config_data.get("enable_group", False)
        group_rules = config.get_group_rules() if enable_group else None

        epg_url = f"{epg_server_url}/{epgname}" if epg_server_url else ""
        txt_path = m3u_dir / "sctv.txt"
        m3u_path = m3u_dir / "sctv.m3u"

        count = 0
        with open(txt_path, "w", encoding="utf-8", newline="\n") as ftxt, open(m3u_path, "w", encoding="utf-8", newline="\n") as fm3u:
            fm3u.write(f'#EXTM3U name="四川电信" x-tvg-url="{epg_url}"\n')
            for ch in channels:
                name, mcast = ch.get("name", "").strip(), ch.get("channel_url", "").strip()
                rtsp_raw, fcc_enable, fec_port = ch.get("rtsp_url", "").strip(), ch.get("fcc_enable", "0"), ch.get("fec_port", "")
                if not name or not mcast: continue

                url = f"{RTP}/rtp/{mcast}" if RTP else f"rtp://{mcast}"
                append = False
                if fcc_enable == "2":
                    ip, pt = ch.get("fcc_ip", ""), ch.get("fcc_port", "")
                    if ip: url += f"?fcc={ip}:{pt}"; append = True
                if fec_port and fec_port != "0": url += f"&fec={fec_port}" if append else f"?fec={fec_port}"

                rtsp_url = None
                if rtsp_raw.startswith("rtsp://"):
                    if "?" in rtsp_raw: rtsp_raw = rtsp_raw.split("?")[0]
                    prefix = f"{RTP}/rtsp/" if RTP else "rtsp://"
                    rtsp_url = rtsp_raw.replace("rtsp://", prefix) + "?playseek=${(b)yyyyMMddHHmmss}-${(e)yyyyMMddHHmmss}"

                url = append_r2h_token(url, r2h_token)
                if rtsp_url: rtsp_url = append_r2h_token(rtsp_url, r2h_token)

                group_str = f",{_apply_group_rules(name, group_rules)}" if enable_group and _apply_group_rules(name, group_rules) else ""
                safe_txt_name = name.replace(",", "，")
                ftxt.write(f"{safe_txt_name},{rtsp_url}#{url}{group_str}\n" if rtsp_url else f"{safe_txt_name},{url}{group_str}\n")

                tvg_logo = config.logo_link(logo_url, epg_server_url, name)
                tvg_id_str = ch.get("tvg_id", name) or name
                attrs = f'tvg-logo="{_sanitize_field(tvg_logo)}" tvg-id="{_sanitize_field(tvg_id_str)}" tvg-name="{_sanitize_field(name)}"'
                if enable_group and _apply_group_rules(name, group_rules): attrs += f' group-title="{_apply_group_rules(name, group_rules)}"'
                if rtsp_url: attrs += f' catchup="default" catchup-source="{rtsp_url}"'
                fm3u.write(f"#EXTINF:-1 {attrs}, {_sanitize_field(name)}\n{url}\n")
                count += 1

        result.update({"success": True, "txt_path": str(txt_path), "m3u_path": str(m3u_path), "count": count, "message": f"已生成 {count} 个频道"})
    except Exception as e:
        result["message"] = f"生成失败: {e}"
    return result