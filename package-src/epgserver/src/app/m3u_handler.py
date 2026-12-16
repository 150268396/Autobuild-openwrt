# -*- coding: utf-8 -*-
"""M3U 处理模块（OpenWrt 精简版）

脚本版直接通过字符串拼接生成 sctv.m3u，不再需要解析和合并 M3U 文件。
这里只保留华为/中兴生成 m3u 时需要的字段转义函数。
"""

def _sanitize_field(s) -> str:
    """M3U 属性值转义：
    - 双引号 → 单引号（属性用双引号包围，内部不能出现双引号）
    - 换行 / 回车 → 空格
    - 首尾去空白
    """
    return (str(s or "")
            .replace('"', "'")
            .replace("\r", " ")
            .replace("\n", " ")
            .strip())