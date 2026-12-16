"""实时同步：轮询本地数据源指纹，有变化就增量重扫。

不依赖 watchdog 等第三方库：每隔几秒对关注目录做一次轻量 stat 扫描
（只看文件名/mtime/size，不读内容），发现变化后防抖 1 秒再触发 ingest.run()。
扫描是增量的（source_file 指纹表），未变化的大文件不会重读。
"""

from __future__ import annotations

import os
import threading
import time
from pathlib import Path

from . import ingest, logsetup, runtime

WATCH_SUFFIXES = (".jsonl", ".json", ".zst", ".zstd", ".gz", ".db", ".sqlite")
MAX_FILES = 6000
SKIP_DIRS = {"node_modules", "__pycache__", ".git", "cache", "Cache", "logs", "log"}


def _sig(targets: list[Path]) -> tuple[int, float, int]:
    count = 0
    newest = 0.0
    total = 0
    for target in targets:
        try:
            if target.is_file():
                st = target.stat()
                count += 1
                total += st.st_size
                newest = max(newest, st.st_mtime)
                continue
            if not target.is_dir():
                continue
        except OSError:
            continue
        for dirpath, dirnames, names in os.walk(target, onerror=lambda _e: None):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for name in names:
                if not name.lower().endswith(WATCH_SUFFIXES):
                    continue
                try:
                    st = os.stat(os.path.join(dirpath, name))
                except OSError:
                    continue
                count += 1
                total += st.st_size
                newest = max(newest, st.st_mtime)
                if count >= MAX_FILES:
                    return count, newest, total
    return count, newest, total


class Watcher(threading.Thread):
    def __init__(self, interval: float = 5.0, debounce: float = 1.2):
        super().__init__(name="tokenpanel-watcher", daemon=True)
        self.interval = max(1.0, float(interval))
        self.debounce = max(0.0, float(debounce))
        self._stop_evt = threading.Event()

    def stop(self) -> None:
        self._stop_evt.set()

    def run(self) -> None:
        log = logsetup.get("watcher")
        runtime.watch_config(True, self.interval)
        try:
            baseline = _sig(ingest.watch_targets())
            runtime.watch_checked()
            while not self._stop_evt.wait(self.interval):
                try:
                    current = _sig(ingest.watch_targets())
                    if current == baseline:
                        runtime.watch_checked()
                        continue
                    if self.debounce:
                        time.sleep(self.debounce)
                    baseline = _sig(ingest.watch_targets())
                    runtime.watch_checked(time.time())
                    # 若正在进行手动/启动扫描，等它结束后下一轮再增量补扫
                    if runtime.scan_status().get("running"):
                        continue
                    result = ingest.run(prepared=False)
                    if result.get("status") == "ok":
                        runtime.watch_synced()
                        added = sum(v.get("added", 0) for v in result.get("sources", {}).values())
                        log.info("实时同步完成：新增 %s 条，用时 %s ms", added, result.get("elapsed_ms"))
                except Exception as exc:  # 监控线程永不因单次异常退出
                    runtime.watch_checked(error=str(exc)[:200])
                    logsetup.capture(exc, "watcher.loop")
        finally:
            runtime.watch_config(False)


def start(interval: float | None = None) -> Watcher | None:
    if interval is None:
        try:
            interval = float(os.environ.get("TP_WATCH_INTERVAL", "5"))
        except ValueError:
            interval = 5.0
    if interval <= 0:
        return None
    watcher = Watcher(interval=interval)
    watcher.start()
    return watcher
