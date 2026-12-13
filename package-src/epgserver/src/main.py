#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import sys
import time as _t
import argparse
import base64
import datetime
import json
import re
import uuid
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import requests
except ImportError:
    import compat_requests
    sys.modules["requests"] = compat_requests
    sys.modules["requests.exceptions"] = compat_requests.exceptions

try:
    from Crypto.Cipher import DES3, DES
except ImportError:
    try:
        import compat_crypto
        sys.modules["Crypto"] = compat_crypto.Crypto
        sys.modules["Crypto.Cipher"] = compat_crypto.Cipher
        from Crypto.Cipher import DES3, DES  # noqa: F401  兼容分支下也绑定名字
    except Exception:
        pass

from app import config
from app import downloader
from app import xml_builder
from app import telecom_epg
from app import zte_epg
from app import yd_epg
from app import epg_parser
from app.channel_groups import normalize_channel_name
from app.logger import logger

PLATFORMS = ["huawei", "zte", "yd"]

def cmd_external() -> bool:
    logger.log("===== 外部 EPG 下载与提取 =====", category="外部EPG")
    sources = [s for s in config.get_epg_sources() if s.get("enabled", True)]
    fail = 0
    
    if sources:
        logger.log(f"外部 EPG 源: {len(sources)} 个", category="外部EPG")
        results = downloader.download_all_epg_sources(log_callback=lambda m: logger.log(m, category="外部EPG"))
        ok = sum(1 for r in results if r and r.get("success"))
        fail += len(results) - ok
        logger.log(f"外部 EPG 下载完成: 成功 {ok} / 失败 {len(results) - ok}", category="外部EPG")
    else:
        logger.log("未配置外部 EPG 源，跳过", category="外部EPG")

    cache_dir = config.EPG_CACHE_DIR
    xml_files = list(cache_dir.glob("*.xml")) if cache_dir.exists() else []
    
    if xml_files:
        logger.log(f"开始解析 {len(xml_files)} 个外部源并提取节目单...", category="外部EPG")
        sources = config.get_epg_sources()
        cache_sources = {}
        for s in sources:
            try:
                cache_sources[downloader.epg_cache_name(s)] = s
            except Exception:
                pass
        external_channels = config.get_external_channels()
        existing_names = {c.get("name") for c in external_channels}
        added = 0

        for xml_file in xml_files:
            try:
                xml_text = xml_file.read_text(encoding="utf-8", errors="replace")
            except Exception as e:
                logger.error(f"读取缓存失败 {xml_file.name}: {e}")
                continue

            source = cache_sources.get(xml_file.name)
            suffix = downloader.external_source_suffix(
                source or {"cache_name": xml_file.name}, xml_file.name)
            source_url = str((source or {}).get("url", "") or "")
            source_remark = str((source or {}).get("remark", "") or "外部源")

            rule = epg_parser.detect_rule(xml_text)
            if rule == "112114":
                progs = epg_parser.extract_programmes_112114(xml_text)
            else:
                progs = epg_parser.extract_programmes_51zmt(xml_text)

            if not progs:
                logger.log(f"  [{xml_file.name}] 未提取到任何节目", category="外部EPG")
                continue

            ch_progs = {}
            for p in progs:
                raw_name = p.get("channel", "")
                if not raw_name: continue
                display_name, tvg_id = normalize_channel_name(raw_name)
                ch_progs.setdefault((display_name, tvg_id), []).append(p)

            count = 0
            for (ch_name, tvg_id), p_list in ch_progs.items():
                if ch_name not in existing_names:
                    external_channels.append({
                        "name": ch_name, "tvg_id": tvg_id, "tvg_name": ch_name,
                        "logic_id": str(uuid.uuid4()), "enabled": True,
                        "sort_order": len(external_channels), "source_type": "external",
                        "source_remark": source_remark, "source_suffix": suffix,
                        "source_url": source_url,
                    })
                    existing_names.add(ch_name)
                    added += 1

                date_progs = {}
                for p in p_list:
                    start_time = epg_parser.format_xmltv_time(p.get("start", ""))
                    if len(start_time) < 8: continue
                    date_str = start_time[:8]
                    date_progs.setdefault(date_str, []).append({
                        "name": ch_name, "start": start_time,
                        "stop": epg_parser.format_xmltv_time(p.get("stop", "")),
                        "title": p.get("title", ""), "desc": p.get("desc", "")
                    })
                
                safe_name = config.safe_filename(ch_name)
                for date_str, d_progs in date_progs.items():
                    save_path = config.JSON_DIR / f"{safe_name}{suffix}_{date_str}.json"
                    tmp = save_path.with_name(save_path.name + ".tmp")
                    tmp.write_text(
                        json.dumps({"programmes": d_progs, "source": "external",
                                    "source_suffix": suffix, "source_url": source_url},
                                   ensure_ascii=False, separators=(',', ':')),
                        encoding="utf-8"
                    )
                    tmp.replace(save_path)
                    count += 1
            logger.log(f"  [{xml_file.name}] 提取完毕：{len(ch_progs)} 个频道 / {count} 个日期文件", category="外部EPG")

        if added > 0:
            config.save_external_channels(external_channels)
            logger.log(f"  [外部频道] 已将 {added} 个新频道写入 external_channels.json", category="外部EPG")
    else:
        logger.log("epg_cache 目录下没有外部源文件，跳过提取", category="外部EPG")

    return fail == 0


def cmd_channels(platform: str) -> bool:
    logger.log(f"===== 更新 {platform} 频道列表 =====", category="调度")
    cfg = config.get_platform_config(platform)
    if not cfg.get("enabled"):
        logger.log(f"{platform} 未启用，跳过", category="调度")
        return True

    if platform == "huawei":
        auth = telecom_epg.telecom_auth(cfg)
        if not auth["success"]:
            logger.error(f"华为：认证失败: {auth.get('message', '')}")
            return False
        r = telecom_epg.telecom_get_channels(auth["host"], auth["cookies"], auth["user_token"], auth["stbid"], cfg)
        if r.get("success"):
            config.save_telecom_channels(r["channels"])
            logger.log(f"华为：频道已保存 ({len(r['channels'])}个)", category="调度")
            merged = config.merge_epg_channels(r["channels"], "huawei")
            if merged.get("added"):
                logger.log(f"华为：已并入 epg_channels.json +{merged['added']}（共 {merged['total']}）",
                           category="调度")
            out = telecom_epg.generate_sctv_files(r["channels"], cfg)
            if out.get("success"):
                logger.log(f"华为：sctv.txt / sctv.m3u 已生成（{out.get('count', 0)} 个频道）", category="调度")
                return True
            logger.error(f"华为：sctv 生成失败: {out.get('message', '')}")
            return False
        logger.error(f"华为：获取频道失败: {r.get('message', '')}")
        return False

    elif platform == "zte":
        auth = zte_epg.zte_auth(cfg)
        if not auth["success"]:
            logger.error(f"中兴：认证失败: {auth.get('message', '')}")
            return False
        r = zte_epg.zte_get_channels(cfg, auth["session"])
        if r.get("success"):
            cached = config.get_zte_channels().get("channels", [])
            channels = zte_epg.merge_manual_channels(cached, r["channels"])
            config.save_zte_channels(channels)
            logger.log(f"中兴：频道已保存 ({len(channels)}个)", category="调度")
            merged = config.merge_epg_channels(channels, "zte")
            if merged.get("added"):
                logger.log(f"中兴：已并入 epg_channels.json +{merged['added']}（共 {merged['total']}）",
                           category="调度")
            out = zte_epg.zte_generate_sctv_files(channels, cfg)
            if out.get("success"):
                logger.log(f"中兴：sctv.txt / sctv.m3u / zte.m3u 已生成"
                           f"（{out.get('count', 0)} 个频道）", category="调度")
                return True
            logger.error(f"中兴：m3u 生成失败: {out.get('message', '')}")
            return False
        logger.error(f"中兴：获取频道失败: {r.get('message', '')}")
        return False

    elif platform == "yd":
        return yd_epg.fetch_channels()
    return False


def cmd_epg(platform: str, days: int = 0) -> bool:
    logger.log(f"===== 下载 {platform} EPG =====", category="调度")
    cfg = config.get_platform_config(platform)
    if not cfg.get("enabled"):
        logger.log(f"{platform} 未启用，跳过", category="调度")
        return True

    if platform == "huawei":
        d = max(1, days or int(cfg.get("epg_days", 7) or 7))
        channels = config.get_telecom_channels().get("channels", [])
        if not channels:
            logger.log("华为：频道缓存为空，先自动补抓频道列表 ...", category="电信EPG")
            if not cmd_channels(platform):
                logger.error("华为：自动补抓频道失败，EPG 终止")
                return False
            channels = config.get_telecom_channels().get("channels", [])
            if not channels:
                logger.error("华为：补抓后频道仍为空，EPG 终止")
                return False

        merged = config.merge_epg_channels(channels, "huawei")
        if merged.get("added"):
            logger.log(f"华为：已并入 epg_channels.json +{merged['added']}（共 {merged['total']}）",
                       category="电信EPG")

        logger.log("华为：重新认证 ...", category="电信EPG")
        auth = telecom_epg.telecom_auth(cfg)
        if not auth["success"]:
            logger.error(f"华为：认证失败: {auth.get('message', '')}")
            return False
        
        today = datetime.date.today()
        dates = [(today + datetime.timedelta(days=i)).strftime("%Y%m%d") for i in range(d)]
        
        total = len(channels)
        logger.log(f"华为：开始下载 {total} 个频道的 EPG（{dates[0]}~{dates[-1]}）", category="电信EPG")
        
        all_epg = {"channels": []}
        ok = fail = 0
        
        for i, ch in enumerate(channels, 1):
            name = ch.get("name", "") or ch.get("channel_id", "")
            t0 = _t.time()
            try:
                r = telecom_epg.telecom_download_epg(
                    auth["host"], auth["cookies"], auth["user_token"], auth["stbid"],
                    ch.get("channel_id", ""), name, dates, cfg
                )
            except Exception as e:
                r = {"success": False, "message": str(e), "programs": []}
            
            dt = _t.time() - t0
            pct = int(i * 100 / total)
            
            if r.get("success") and r.get("programs"):
                ok += 1
                all_epg["channels"].append({"name": name, "programs": r["programs"]})
                logger.log(f"  [{i}/{total} {pct:3d}%] [成功] {name}: {len(r['programs'])} 条 ({dt:.1f}s)", category="电信EPG")
            else:
                fail += 1
                logger.log(f"  [{i}/{total} {pct:3d}%] [无数据] {name}: 空节目单 ({dt:.1f}s)", category="电信EPG")
            _t.sleep(0.2)

        logger.log(f"华为：EPG 下载完成，成功 {ok} / 失败 {fail}", category="电信EPG")
        sync = telecom_epg.telecom_sync_to_server(all_epg, cfg)
        if not sync.get("success"):
            logger.error(f"华为：JSON 写入失败: {sync.get('message', '')}", category="电信EPG")
            return False
        logger.log(f"华为：JSON 已写入（{sync.get('saved_files', 0)} 个日期文件）", category="电信EPG")

        # 同步生成华为专属 XML（epg_telecom.xml/.gz）；主 epg.xml 仍由 generate 重建
        try:
            xml_result = xml_builder.build_telecom_xml(
                log_callback=lambda m: logger.log(m, category="电信EPG"), platform="huawei")
            if xml_result.get("success"):
                logger.log(f"华为：{config.platform_xml_name('huawei')} 已重建"
                           f"（{xml_result.get('channel_count', 0)} 频道 / "
                           f"{xml_result.get('programme_count', 0)} 节目）", category="电信EPG")
            else:
                logger.error(f"华为：平台 XML 生成失败: {xml_result.get('error', '')}", category="电信EPG")
        except Exception as e:
            logger.error(f"华为：平台 XML 生成异常: {e}", category="电信EPG")

        return fail == 0

    elif platform == "zte":
        d = days or int(cfg.get("epg_days", 8))
        r = zte_epg.run_zte_job(cfg, days=d, force_fetch=False, auto_fetch=True, log=lambda m: logger.log(m))
        return r.get("success", False)

    elif platform == "yd":
        d = days or int(cfg.get("epg_days", 4))
        ok = yd_epg.fetch_epg(d)
        if not ok:
            return False
        # 同步生成移动专属 XML（epg_yd.xml/.gz）；主 epg.xml 仍由 generate 重建
        try:
            xml_result = xml_builder.build_telecom_xml(
                log_callback=lambda m: logger.log(m, category="移动EPG"), platform="yd")
            if xml_result.get("success"):
                logger.log(f"移动：{config.platform_xml_name('yd')} 已重建"
                           f"（{xml_result.get('channel_count', 0)} 频道 / "
                           f"{xml_result.get('programme_count', 0)} 节目）", category="移动EPG")
            else:
                logger.error(f"移动：平台 XML 生成失败: {xml_result.get('error', '')}", category="移动EPG")
        except Exception as e:
            logger.error(f"移动：平台 XML 生成异常: {e}", category="移动EPG")
        return True

    return False


def cmd_generate(platform=None) -> bool:
    all_sources = platform == "all"
    if all_sources:
        platform = None
    logger.log("===== 开始合并 XML 和 M3U =====", category="合并")
    xml_result = xml_builder.build_xml(
        log_callback=lambda m: logger.log(m, category="EPG"),
        platform=platform, all_sources=all_sources)
    
    telecom_cfg = config.get_platform_config("huawei")
    epg_server_url = telecom_cfg.get("epg_server_url", "").rstrip("/")
    epgname = config.get_epg_filename()
    epg_url = f"{epg_server_url}/{epgname}" if epg_server_url else ""

    sctv_path = config.M3U_DIR / "sctv.m3u"
    yd_path = config.M3U_DIR / "yd.m3u"
    final_path = config.M3U_DIR / "iptv.m3u"
    
    header = f'#EXTM3U x-tvg-url="{epg_url}"' if epg_url else '#EXTM3U'

    # 合并策略：
    # - 以 tvg-id（没有则用 EXTINF 末尾显示名）作为频道 key；
    # - 同一个频道只保留第一条 #EXTINF；
    # - 后续来源里重复出现的频道，只丢它的 #EXTINF 行，播放地址追加到已保留频道下面。
    #   这样同一频道可以保留 sctv / yd 两套不同播放地址。
    preamble = []
    blocks = []
    by_key = {}
    current = None
    tvg_re = re.compile(r'tvg-id="([^"]*)"')

    def _channel_key(extinf):
        m = tvg_re.search(extinf)
        return m.group(1) if m else extinf.rsplit(",", 1)[-1].strip()

    for path in (sctv_path, yd_path):
        if not path.exists():
            continue
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#EXTM3U"):
                continue

            # 合并时过滤掉 HLS 标签（单文件里留着，合并文件里不要）
            if line.startswith("#EXT-X-VERSION"):
                continue

            if line.startswith("#EXTINF"):
                ch_key = _channel_key(line)
                if ch_key in by_key:
                    # 重复频道：不写第二条 #EXTINF，后续 URL 仍挂到已有频道块
                    current = by_key[ch_key]
                    continue
                current = {"lines": [line]}
                by_key[ch_key] = current
                blocks.append(current)
                continue

            if current is None:
                preamble.append(line)
            else:
                current["lines"].append(line)

    final_lines = [header] + preamble
    for block in blocks:
        final_lines.extend(block["lines"])

    final_path.write_text('\n'.join(final_lines) + '\n', encoding="utf-8")
    logger.log(f"合并成功 -> {final_path} (EPG: {epg_url})", category="合并")
    if not xml_result.get("success"):
        logger.error(f"XML 生成失败: {xml_result.get('error', '')}", category="合并")
    return bool(xml_result.get("success"))


def cmd_status():
    print("=" * 40)
    print("           IPTV 运行状态检查")
    print("=" * 40)
    for p in PLATFORMS:
        cfg = config.get_platform_config(p)
        enabled = cfg.get("enabled", False)
        status_str = "已启用" if enabled else "未启用"
        count = len(config.get_platform_channels(p).get("channels", []))
        print(f"[{config.platform_label(p)}] 状态: {status_str}, 缓存频道: {count} 个")
    huawei_on = bool(config.get_platform_config("huawei").get("enabled"))
    zte_on = bool(config.get_platform_config("zte").get("enabled"))
    active = config.get_active_platform()
    active_on = bool(config.get_platform_config(active).get("enabled"))
    any_on = any(bool(config.get_platform_config(p).get("enabled")) for p in PLATFORMS)
    if huawei_on and zte_on:
        print("-" * 40)
        print("[配置警告] 华为电信与中兴电信不能同时启用；")
        print(f"           当前主平台: {config.platform_label(active)}，")
        print("           请把其中一个的 enabled 改为 false。")
    elif any_on and not active_on:
        print("-" * 40)
        print(f"[配置警告] 主平台 {config.platform_label(active)} 未启用；")
        print("           channels/epg 会跳过它，请修改 telecom_huawei.platform 或启用该平台。")
    print("-" * 40)
    print(f"输出目录: {config.WEB_ROOT}")
    print(f"最终 M3U: {config.M3U_DIR / 'iptv.m3u'}")
    print(f"最终 EPG: {config.get_epg_path()}")
    print("=" * 40)


def cmd_find_key() -> bool:
    logger.log("===== 华为反推加密 key =====", category="反推")
    cfg = config.get_platform_config("huawei")
    authenticator = str(cfg.get("Authenticator", "") or "")
    if not authenticator or "抓包" in authenticator:
        logger.error("未配置有效的 Authenticator，无法反推 key")
        return False
    from app.crypt_1 import find_key_parallel
    found = find_key_parallel(authenticator)
    if not found:
        return False
    key = found[0]
    cfg = config.get_platform_config("huawei")
    cfg["key"] = key
    config.save_platform_config("huawei", cfg)
    logger.log(f"key={key} 已写入 app_config.json 的 telecom_huawei.key", category="反推")
    try:
        auth = telecom_epg.telecom_auth(config.get_platform_config("huawei"))
        if auth.get("success"):
            logger.log("已用新 key 认证成功，Authenticator 已更新", category="反推")
    except Exception as e:
        logger.error(f"新 key 验证认证失败: {e}")
    return True


def cmd_cleanup() -> bool:
    removed_xml = config.cleanup_old_epg_files()
    downloader.cleanup_old_files(log_callback=lambda m: logger.log(m, category="清理"))
    logger.log(f"清理完成：移除旧 XML {len(removed_xml)} 个"
               + (f" ({', '.join(removed_xml)})" if removed_xml else ""), category="清理")
    return True


def _platforms_for(action: str, requested: str) -> list:
    """解析本次要跑的频道/EPG 平台。

    华为电信与中兴电信互斥，只能有一个是主平台：
    - 显式 --platform huawei/zte/yd：只跑指定平台（用于单平台排障）；
    - --platform all 或 all 不带 --platform：当前主平台 + 移动（若启用）；
    - channels/epg 不带 --platform：只跑当前主平台。
    """
    if requested and requested != "all":
        return [requested]
    if requested == "all" or action == "all":
        active = config.get_active_platform()
        platforms = [active]
        if active != "yd" and config.get_platform_config("yd").get("enabled"):
            platforms.append("yd")
        return platforms
    return [config.get_active_platform()]


def cmd_config(sub, rest):
    """通用配置段读写：config get <section> | config set <section> <base64-json>"""
    rest = list(rest or [])
    if sub == "get":
        section = rest[0] if rest else ""
        try:
            data = config.get_config_section(section)
        except Exception as e:
            print(f"config get {section} 失败: {e}", file=sys.stderr)
            return False
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return True
    if sub == "set":
        if len(rest) < 2:
            print("用法: config set <section> <base64-json>", file=sys.stderr)
            return False
        section = rest[0]
        try:
            data = json.loads(base64.b64decode(rest[1]).decode("utf-8"))
        except Exception as e:
            print(f"config set {section} 解码失败: {e}", file=sys.stderr)
            return False
        ok = config.save_config_section(section, data)
        if ok:
            print(f"已保存 {section}")
        else:
            print(f"保存 {section} 失败", file=sys.stderr)
        return ok
    print("用法: config get <section> | config set <section> <base64-json>", file=sys.stderr)
    return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["channels", "epg", "generate", "external",
                                           "status", "all", "find-key", "cleanup", "config"])
    parser.add_argument("sub", nargs="?", default=None)
    parser.add_argument("rest", nargs="*", default=[])
    parser.add_argument("--platform", default=None, choices=PLATFORMS + ["all"])
    parser.add_argument("--days", type=int, default=0)
    args = parser.parse_args()

    platforms = _platforms_for(args.action, args.platform)
    generate_platform = args.platform if args.platform in PLATFORMS or args.platform == "all" else None
    # all 不带 --platform：最后按“全部频道”生成主 XML；显式 --platform 则按该平台。
    if args.action == "all" and args.platform is None:
        generate_platform = "all"
    ok = True

    if args.action == "channels":
        for p in platforms: ok = cmd_channels(p) and ok
    elif args.action == "epg":
        for p in platforms: ok = cmd_epg(p, args.days) and ok
    elif args.action == "generate":
        ok = cmd_generate(generate_platform)
    elif args.action == "external":
        ok = cmd_external()
    elif args.action == "status":
        cmd_status()
    elif args.action == "find-key":
        ok = cmd_find_key()
    elif args.action == "cleanup":
        ok = cmd_cleanup()
    elif args.action == "config":
        ok = cmd_config(args.sub, args.rest)
    elif args.action == "all":
        for p in platforms: ok = cmd_channels(p) and ok
        _t.sleep(5)
        for p in platforms: ok = cmd_epg(p, args.days) and ok
        ok = cmd_external() and ok
        ok = cmd_generate(generate_platform) and ok

    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()