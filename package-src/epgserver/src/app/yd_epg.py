# -*- coding: utf-8 -*-
"""移动平台 EPG 抓取核心模块"""
import os
import json
import re
import time
import urllib.parse
from datetime import datetime, timedelta
from .channel_groups import normalize_channel_name

import requests
from . import config
from .logger import logger

def get_yd_config():
    return config.get_platform_config("yd")

def _format_time(ts):
    return (datetime.utcfromtimestamp(ts) + timedelta(hours=8)).strftime("%Y%m%d%H%M%S +0800")

def _get_cctv_num(name):
    if 'CCTV5+' in name: return 5.5
    m = re.search(r'CCTV-(\d+)', name, re.I)
    return int(m.group(1)) if m else 999

def fetch_channels() -> bool:
    yd_conf = get_yd_config()
    base_url = yd_conf.get("URL_SEARCH", "")
    bims = yd_conf.get("BIMS_ABILITY_STRING", "")
    yauth = yd_conf.get("YAUTH", "")
    proxy_prefix = yd_conf.get("PROXY_PREFIX", "")

    if not base_url or not yauth:
        logger.error("移动：缺少 URL_SEARCH 或 YAUTH 配置")
        return False

    if "BIMS_ABILITY_STRING=" not in base_url and bims:
        bims_decoded = urllib.parse.unquote(bims)
        sep = "&" if "?" in base_url else "?"
        base_url += f"{sep}BIMS_ABILITY_STRING={urllib.parse.quote(bims_decoded)}"

    logger.log("移动：正在请求 vipersearch 获取频道...", category="移动EPG")
    headers = {"YAUTH": yauth, "User-Agent": "okhttp/3.12.0"}
    
    try:
        res = requests.get(base_url, headers=headers, timeout=15)
        res.raise_for_status()
        data = json.loads(res.text)
        if not isinstance(data, list):
            return False
    except Exception as e:
        logger.error(f"移动：获取频道请求失败 {e}")
        return False

    extra_streams = [
        {"name": "成都新闻综合", "ip": "239.10.0.11", "prefix": "HD-1500k-1080P-", "suffix": "scchengdu"},
        {"name": "成都经济资讯", "ip": "239.10.0.12", "prefix": "SD-1500k-576P-", "suffix": "scchengdu2"},
        {"name": "凉山新闻综合", "ip": "239.10.0.64", "prefix": "SD-2500k-576P-", "suffix": "scliangshanxwzh"},
        {"name": "凉山彝语综合", "ip": "239.10.0.65", "prefix": "SD-2500k-576P-", "suffix": "scliangshanyy"},
    ]

    processed = []
    seen = set()
    for ch in data:
        raw_name = ch.get('channelName', '未知')
        # 显示名保留原始空格（如 CCTV16 4K），tvg-id 用紧凑名
        display_name, tvg_id = normalize_channel_name(raw_name)
        
        url = ch.get('livePlayUrl', '')
        key = tvg_id or display_name
        if key not in seen and url:
            seen.add(key)
            match = re.search(r'rtp://@?([0-9\.]+:5140)', url)
            if match:
                processed.append({'uuid': ch.get('uuid'), 'name': display_name, 'tvg_id': tvg_id,
                                  'url': f"{proxy_prefix}{match.group(1)}?fcc=183.223.164.65:8027&fec=5142"})

    for c in extra_streams:
        display_name, tvg_id = normalize_channel_name(c["name"])
        key = tvg_id or display_name
        if key not in seen:
            processed.append({'uuid': c["prefix"]+c["suffix"], 'name': display_name, 'tvg_id': tvg_id,
                              'url': f"{proxy_prefix}{c['ip']}:5140?fcc=183.223.164.65:8027&fec=5142"})
            seen.add(key)

    processed.sort(key=lambda x: (1 if 'CCTV' in x['name'] else 2, _get_cctv_num(x['name']), x['name']))
    
    path = config.platform_channels_file("yd")
    with open(path, "w", encoding="utf-8") as f:
        # 这里存进 JSON 的 name 保留显示名，tvg_id 用于 M3U/EPG 匹配
        json.dump({"channels": processed, "updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}, f, ensure_ascii=False, indent=2)
        
    m3u_path = config.M3U_DIR / "yd.m3u"
    # 保留 #EXT-X-VERSION:3 保证单独用 yd.m3u 也没问题
    m3u = '#EXTM3U\n#EXT-X-VERSION:3\n\n'
    for ch in processed:
        tvg_id = ch.get("tvg_id") or ch["name"]
        m3u += f'#EXTINF:-1 tvg-id="{tvg_id}" tvg-name="{ch["name"]}",{ch["name"]}\n{ch["url"]}\n\n'
    m3u_path.write_text(m3u, encoding="utf-8")

    merged = config.merge_epg_channels(processed, "yd")
    if merged.get("added"):
        logger.log(f"移动：已并入 epg_channels.json +{merged['added']}（共 {merged['total']}）",
                   category="移动EPG")

    logger.log(f"移动：频道抓取成功，共 {len(processed)} 个台", category="移动EPG")
    return True

def fetch_epg(days: int, auto_fetch: bool = True) -> bool:
    yd_conf = get_yd_config()
    path = config.platform_channels_file("yd")

    channels = []
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            channels = data.get("channels", []) if isinstance(data, dict) else []
            if not isinstance(channels, list):
                channels = []
        except Exception as e:
            logger.warning(f"移动：读取频道缓存失败 {e}，将尝试重新抓取")

    if not channels:
        if not auto_fetch:
            logger.error("移动：找不到频道缓存，请先执行 channels")
            return False
        logger.log("移动：频道缓存为空，先自动补抓频道列表 ...", category="移动EPG")
        if not fetch_channels():
            logger.error("移动：自动补抓频道失败，EPG 终止")
            return False
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            channels = data.get("channels", []) if isinstance(data, dict) else []
            if not isinstance(channels, list):
                channels = []
        except Exception as e:
            logger.error(f"移动：补抓后读取频道缓存失败: {e}")
            return False

    if not channels:
        logger.error("移动：补抓后频道仍为空，EPG 终止")
        return False

    bims = yd_conf.get("BIMS_ABILITY_STRING", "")
    yauth = yd_conf.get("YAUTH", "")
    uid = yd_conf.get("EPG_UID", "")
    user_id = yd_conf.get("USER_ID", "")
    token = yd_conf.get("USER_TOKEN", "")

    referer = f"http://jtdsepg.sctv.com/deep/watchtv_sc/index.html?catgId=ysten-cctv-1&businessType=livereplay&mediaType=live&fromwhere=playback&userId={uid}&source=&fromChannel=&platformId=2&UserID={user_id}&UserToken={token}"
    headers = {"User-Agent": "gefo8(ysten) v05b", "Accept": "*/*", "Accept-Encoding": "gzip", "Referer": referer, "YAUTH": yauth, "Connection": "close"}

    epg_dates = [datetime.now() - timedelta(days=i) for i in range(days-1, 0, -1)] + [datetime.now()] + [datetime.now() + timedelta(days=i) for i in range(1, 2)]
    start_str, end_str = epg_dates[0].strftime("%Y-%m-%d"), epg_dates[-1].strftime("%Y-%m-%d")
    logger.log(f"移动：开始下载 {len(channels)} 个频道的 EPG（{start_str} ~ {end_str}）...", category="移动EPG")
    
    epg_map = {}
    new_channels = []
    total = len(channels)
    ok = fail = 0

    for idx, ch in enumerate(channels, 1):
        name = ch.get("name", "")
        t0 = time.time()
        programs_count = 0
        result_code = ""
        error_msg = ""

        params = {"uuid": ch['uuid'], "startDate": start_str, "endDate": end_str, "templateId": "", "abilityString": urllib.parse.unquote(bims), "random": str(time.time())}
        try:
            res = requests.get("http://223.87.23.19:7070/ysten-wtv-epg/epg/wtv/pglist", params=params, headers=headers, timeout=8)
            data = res.json()
            result_code = str(data.get("resultCode", ""))
            if result_code == "000":
                new_channels.append({"name": name, "tvg_id": ch.get("tvg_id") or name})
                for day in data.get("content", []):
                    for prog in day.get("programs", []):
                        if not prog.get("startTime") or not prog.get("programName"): continue
                        date_str = (datetime.utcfromtimestamp(prog["startTime"]) + timedelta(hours=8)).strftime("%Y%m%d")
                        epg_map.setdefault((name, date_str), []).append({
                            "title": prog["programName"].replace("<","").replace(">",""), "start": _format_time(prog["startTime"]), "stop": _format_time(prog["endTime"])
                        })
                        programs_count += 1
        except Exception as e:
            error_msg = str(e)

        dt = time.time() - t0
        pct = int(idx * 100 / total) if total else 0

        if result_code == "000" and programs_count > 0:
            ok += 1
            logger.log(
                f"  [{idx}/{total} {pct:3d}%] [成功] {name}: {programs_count} 条 ({dt:.1f}s)",
                category="移动EPG")
        else:
            fail += 1
            if error_msg:
                detail = f"请求失败: {error_msg[:80]}"
            elif result_code and result_code != "000":
                detail = f"接口返回 {result_code}"
            else:
                detail = "空节目单"
            logger.log(
                f"  [{idx}/{total} {pct:3d}%] [无数据] {name}: {detail} ({dt:.1f}s)",
                category="移动EPG")
        time.sleep(0.2)

    logger.log(f"移动：EPG 下载完成，成功 {ok} / 失败 {fail}", category="移动EPG")

    for (name, date_str), progs in epg_map.items():
        save_path = config.JSON_DIR / f"{config.safe_filename(name)}{config.YD_EPG_SUFFIX}_{date_str}.json"
        tmp = save_path.with_name(save_path.name + ".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"programmes": progs, "source": "yd"}, f, ensure_ascii=False, separators=(',', ':'))
        os.replace(tmp, save_path)

    merged = config.merge_epg_channels(new_channels, "yd")
    if merged.get("added"):
        logger.log(f"移动：已并入 epg_channels.json +{merged['added']}（共 {merged['total']}）",
                   category="移动EPG")

    logger.log(f"移动：JSON 已写入（{len(epg_map)} 个日期文件）", category="移动EPG")
    return True