"""Adapter 公共契约。

每个客户端一个 adapter，职责只有一件：把本地原始记录翻译成两种统一记录之一。

- 事件（可累加）：一次模型调用产生一行 → 进 usage_event
- 快照（覆盖）：会话累计值 → 进 credit_snapshot

adapter 不允许抛异常打断整体扫描；出错记进 errors，继续处理下一个文件。
"""

from __future__ import annotations

import os
import sqlite3
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", ".cache"}


def iter_files(
    root: Path,
    suffixes: tuple[str, ...],
    prefix: str | None = None,
    limit: int | None = None,
) -> Iterator[Path]:
    """安全遍历：单目录读取失败不中断，兼容 Windows 超长路径。

    Python 3.10 的 pathlib.rglob 会在超过 260 字符的路径上抛 FileNotFoundError，
    而 os.walk 可以通过 onerror 忽略并继续，3.10 与 3.13 行为一致。
    """
    count = 0
    for dirpath, dirnames, names in os.walk(root, onerror=lambda _e: None):
        # 这些目录里不可能放会话记录，跳过能省下大量无谓遍历
        dirnames[:] = [d for d in dirnames if d.lower() not in SKIP_DIRS]
        for name in names:
            if prefix and not name.startswith(prefix):
                continue
            if not name.endswith(suffixes):
                continue
            yield Path(dirpath) / name
            count += 1
            if limit is not None and count >= limit:
                return


@dataclass
class ScanResult:
    events: list[tuple] = field(default_factory=list)
    credits: list[tuple] = field(default_factory=list)
    sessions: list[tuple] = field(default_factory=list)
    files: int = 0
    errors: list[str] = field(default_factory=list)

    def merge(self, other: ScanResult) -> None:
        self.events.extend(other.events)
        self.credits.extend(other.credits)
        self.sessions.extend(other.sessions)
        self.files += other.files
        self.errors.extend(other.errors)


MAX_TOKENS_PER_CALL = 2_000_000_000  # 单次调用不可能超过此量级，超出视为脏数据


def _tokens(value) -> int:
    """把任意输入收敛成非负整数，避免脏数据把统计带偏。"""
    try:
        n = int(value)
    except (TypeError, ValueError):
        return 0
    if n <= 0:
        return 0
    return min(n, MAX_TOKENS_PER_CALL)


class Adapter:
    name = "base"
    # 类级默认值：子类若重写 __init__ 且未调用 super()，也不会缺属性
    progress: Callable[[int], None] | None = None

    def __init__(self, root: Path):
        self.root = Path(root)

    def report(self, count: int) -> None:
        """进度回调；任何异常都不能影响采集本身。"""
        if self.progress is None:
            return
        try:
            self.progress(count)
        except Exception:
            pass

    def available(self) -> bool:
        return self.root.exists()

    def unavailable_reason(self) -> str:
        """不可用时给出准确原因，不要一律说成「不存在」。"""
        return "数据源不存在"

    def scan(self, conn: sqlite3.Connection, force: bool = False) -> ScanResult:
        raise NotImplementedError

    # ---------------------------------------------------------- 工具

    @staticmethod
    def event(
        client: str,
        session_id: str,
        event_key: str,
        ts_ms: int,
        project: str | None,
        model: str | None,
        input_tokens: int = 0,
        output_tokens: int = 0,
        cache_read: int = 0,
        cache_write: int = 0,
        reasoning: int = 0,
        cost_usd: float | None = None,
        precision: str = "exact",
        provider: str | None = None,
        credits: float | None = None,
        latency_ms: int | None = None,
        first_token_ms: int | None = None,
        status: str = "ok",
        source: str | None = None,
    ) -> tuple:
        """构造一条事件行，字段顺序与 db.EVENT_COLUMNS 严格一致。"""
        return (
            client,
            session_id or "(unknown)",
            event_key,
            int(ts_ms),
            project,
            model,
            _tokens(input_tokens),
            _tokens(output_tokens),
            _tokens(cache_read),
            _tokens(cache_write),
            _tokens(reasoning),
            cost_usd,  # 源端自带成本时直接写入，None 则由 pricing 回算
            "native" if cost_usd is not None else None,
            precision,
            provider or None,
            float(credits) if isinstance(credits, (int, float)) and credits > 0 else None,
            int(latency_ms) if isinstance(latency_ms, (int, float)) and latency_ms > 0 else None,
            int(first_token_ms) if isinstance(first_token_ms, (int, float)) and first_token_ms > 0 else None,
            status or "ok",
            source,
        )

    @staticmethod
    def session(
        client: str,
        session_id: str,
        title: str | None = None,
        project: str | None = None,
        model: str | None = None,
        first_ts: int | None = None,
        last_ts: int | None = None,
        source: str | None = None,
        path: str | None = None,
        extra_json: str | None = None,
    ) -> tuple:
        """构造一条会话元信息行。"""
        return (
            client,
            session_id or "(unknown)",
            (title or "").strip()[:300] or None,
            project,
            model,
            int(first_ts) if first_ts else None,
            int(last_ts) if last_ts else None,
            source,
            path,
            extra_json,
        )


def clean_title(text: str | None, limit: int = 120) -> str | None:
    """把一段消息正文压成单行标题。"""
    if not text:
        return None
    for line in str(text).splitlines():
        s = " ".join(line.split())
        if s and not s.startswith(("<", "```")):
            return s[:limit]
    return None


def text_of_content(content: Any) -> str:
    """从各种消息 content 结构里提取纯文本。"""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict):
                if block.get("type") in ("text", "input_text", "output_text") and block.get("text"):
                    parts.append(str(block["text"]))
                elif block.get("type") == "tool_result" and isinstance(block.get("content"), str):
                    parts.append(block["content"])
        return "\n".join(parts)
    return ""


def parse_iso_ms(value: str) -> int | None:
    """解析 ISO8601（含 Z）为毫秒时间戳。失败返回 None。"""
    if not value:
        return None
    s = value.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return int(dt.timestamp() * 1000)


def to_ms(value: Any) -> int | None:
    """兼容秒 / 毫秒 / ISO 字符串三种时间戳表达。"""
    if value is None:
        return None
    if isinstance(value, str):
        if value.isdigit():
            n = int(value)
            return n * 1000 if n < 10**11 else n
        return parse_iso_ms(value)
    if isinstance(value, (int, float)):
        n = int(value)
        if n <= 0:
            return None
        return n * 1000 if n < 10**11 else n
    return None


def short_project(path: str | None) -> str | None:
    """把 Windows 长路径压成可读的项目名，保留末两级。"""
    if not path:
        return None
    p = str(path).replace("\\", "/").rstrip("/")
    if not p:
        return None
    parts = [x for x in p.split("/") if x]
    if not parts:
        return None
    if len(parts) >= 2:
        return "/".join(parts[-2:])
    return parts[-1]
