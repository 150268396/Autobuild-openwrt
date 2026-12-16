# -*- coding: utf-8 -*-
"""日志输出（OpenWrt 无文件版）

只 print 到 stdout，不写文件、不分类。
需要留历史就 cron 重定向 `>> cron.log`；不想看就丢 `/dev/null`。
"""
import datetime
import sys


class Logger:
    def log(self, message: str, category: str = "", date_str=None):
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        safe = str(message).replace("\r", "\\r").replace("\n", "\\n")
        try:
            print(f"[{ts}] {safe}", file=sys.stdout, flush=True)
        except Exception:
            pass

    def info(self, msg, category=""):    self.log(msg, category)
    def error(self, msg, category=""):   self.log(msg, category)
    def warning(self, msg, category=""): self.log(msg, category)

    # 原 Web 版用到的方法，全部空实现（防残留调用）
    def add_extra_sink(self, fn):    pass
    def remove_extra_sink(self, fn): pass
    def set_extra_sink(self, fn):    pass
    def get_global(self, *a, **k):   return []


logger = Logger()