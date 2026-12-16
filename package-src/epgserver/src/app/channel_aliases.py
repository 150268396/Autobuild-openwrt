# -*- coding: utf-8 -*-
"""频道同频别名映射配置表（默认种子）

注意：运行时实际读取的是 DATA_ROOT 下的 channel_aliases.json；
本文件只是“没有 JSON 时的默认值/种子”。
网页（LuCI → EPG Server → 高级配置 → 频道别名）会读写那个 JSON。

规则：
- 只要在这里登记过的频道，都会被归到右侧指定的 tvg_id 下。
- 系统会自动把它们原本的名字作为 <display-name> 写入 EPG，完美匹配 M3U。
- 不在这个表里的频道，原汁原味保留原始名字，绝不瞎截断！
"""

CHANNEL_ALIASES = {
    # ── 你指定的同频别名归类 ──
    "CCTV4中文国际欧洲": {"name": "CCTV4欧洲", "tvg_id": "CCTV4欧洲"},
    "CCTV4欧洲": {"name": "CCTV4欧洲", "tvg_id": "CCTV4欧洲"},
    "CCTV4中文国际美洲": {"name": "CCTV4美洲", "tvg_id": "CCTV4美洲"},
    "CCTV4美洲": {"name": "CCTV4美洲", "tvg_id": "CCTV4美洲"},
    "CGTN英语": {"name": "CGTN", "tvg_id": "CGTN"},
    "CGTN": {"name": "CGTN", "tvg_id": "CGTN"},

    # ── 特殊频道 ──
    "中国教育1台": {"name": "中国教育1台", "tvg_id": "CETV1"},
    "中国教育一台": {"name": "中国教育1台", "tvg_id": "CETV1"},
    "CETV1": {"name": "中国教育1台", "tvg_id": "CETV1"},
    
    "中国教育2台": {"name": "中国教育2台", "tvg_id": "CETV2"},
    "中国教育二台": {"name": "中国教育2台", "tvg_id": "CETV2"},
    "CETV2": {"name": "中国教育2台", "tvg_id": "CETV2"},
    
    "中国教育4台": {"name": "中国教育4台", "tvg_id": "CETV4"},
    "中国教育四台": {"name": "中国教育4台", "tvg_id": "CETV4"},
    "CETV4": {"name": "中国教育4台", "tvg_id": "CETV4"},

    # ── 四川频道映射 ──
    "SCTV2": {"name": "四川经济", "tvg_id": "SCTV2"},
    "SCTV3": {"name": "四川文化旅游", "tvg_id": "SCTV3"},
    "SCTV4": {"name": "四川新闻", "tvg_id": "SCTV4"},
    "SCTV5": {"name": "四川影视文艺", "tvg_id": "SCTV5"},
    "SCTV6": {"name": "四川星空购物", "tvg_id": "SCTV6"},
    "SCTV7": {"name": "四川妇女儿童", "tvg_id": "SCTV7"},
    "SCTV科教": {"name": "四川科教", "tvg_id": "SCTV科教"},
    
    # ── 央视频道映射 ──
    "CCTV5+": {"name": "CCTV5+", "tvg_id": "CCTV5+"},
    "CCTV5＋": {"name": "CCTV5+", "tvg_id": "CCTV5+"},
    "CCTV少儿": {"name": "CCTV14", "tvg_id": "CCTV14"},
    "CCTV14少儿": {"name": "CCTV14", "tvg_id": "CCTV14"},

    # ── 其他频道映射 ──
    "卡酷少儿": {"name": "卡酷少儿", "tvg_id": "卡酷少儿"},
    "卡酷动画": {"name": "卡酷少儿", "tvg_id": "卡酷少儿"},
}