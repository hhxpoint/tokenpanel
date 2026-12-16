"""CC Switch 请求日志：~/.cc-switch/cc-switch.db → proxy_request_logs

CC Switch 会把 Claude Code / dsh / WorkBuddy 等会话日志整理成逐请求记录，
并附带耗时、首字延迟、状态码与成本。这里把它作为「增强数据源」导入：

- 请求标识与原生适配器对齐（如 `workbuddy:<session>:<eventId>` → `<eventId>`），
  数据库主键相同，合并时由 db.upsert_events 去重并补齐延迟/成本字段，
  因此不会与原生解析重复计数。
- CC Switch 没装的机器上该适配器直接跳过。
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from .. import db, registry
from .base import Adapter, ScanResult

PROVIDER_PLACEHOLDER = {
    "_workbuddy_session": "WorkBuddy 本地会话",
    "_dsh_session": "DeepSeek Harness 本地会话",
    "_session": "Claude Code 本地会话",
}


def normalize_request_id(request_id: str) -> str:
    """把 CC Switch 的请求 ID 还原成与原生适配器一致的事件键。"""
    rid = (request_id or "").strip()
    if not rid:
        return rid
    parts = rid.split(":")
    if len(parts) >= 2 and parts[0] in ("session", "dsh"):
        return parts[1]
    if len(parts) >= 3 and parts[0] == "workbuddy":
        return parts[-1]
    if len(parts) == 2 and parts[0] == "workbuddy":
        return parts[1]
    return rid


def normalize_ts(value) -> int:
    """CC Switch 的 created_at 是秒级，这里统一成毫秒。"""
    try:
        n = int(value)
    except (TypeError, ValueError):
        return 0
    if n <= 0:
        return 0
    return n * 1000 if n < 10**11 else n


class CcSwitchAdapter(Adapter):
    name = "ccswitch"

    def available(self) -> bool:
        return self.root.exists() and self.root.is_file()

    def _stat_key(self) -> tuple[float, int]:
        """数据库与 -wal 任一变化都要重扫（WAL 模式新写入先落在 wal）。"""
        mtime = 0.0
        size = 0
        for suffix in ("", "-wal"):
            p = Path(str(self.root) + suffix)
            try:
                st = p.stat()
            except OSError:
                continue
            mtime = max(mtime, st.st_mtime)
            size += st.st_size
        return mtime, size

    def scan(self, conn: sqlite3.Connection, force: bool = False) -> ScanResult:
        res = ScanResult()
        if not self.available():
            return res
        mtime, size = self._stat_key()
        res.files = 1
        if not force and not db.should_scan(conn, str(self.root), mtime, size):
            return res
        try:
            events = self._read()
            res.events.extend(events)
            db.mark_file(conn, str(self.root), self.name, mtime, size, len(events))
        except Exception as exc:
            res.errors.append(f"cc-switch.db: {exc}")
        return res

    def _read(self) -> list[tuple]:
        uri = f"file:{self.root.as_posix()}?mode=ro"
        src = sqlite3.connect(uri, uri=True, timeout=3)
        src.row_factory = sqlite3.Row
        try:
            names: dict[tuple[str, str], str] = {}
            try:
                for r in src.execute("SELECT id, app_type, name FROM providers"):
                    names[(str(r["id"]), str(r["app_type"]))] = str(r["name"] or "")
            except sqlite3.Error:
                pass

            cols = {r[1] for r in src.execute("PRAGMA table_info(proxy_request_logs)")}
            if not cols:
                return []
            wanted = [
                "request_id", "provider_id", "app_type", "model", "request_model",
                "input_tokens", "output_tokens", "cache_read_tokens", "cache_creation_tokens",
                "total_cost_usd", "latency_ms", "first_token_ms", "duration_ms",
                "status_code", "session_id", "created_at", "data_source",
            ]
            select = ", ".join(c if c in cols else f"NULL AS {c}" for c in wanted)
            out: list[tuple] = []
            for row in src.execute(f"SELECT {select} FROM proxy_request_logs"):
                ts = normalize_ts(row["created_at"])
                if not ts:
                    continue
                tokens = (
                    int(row["input_tokens"] or 0)
                    + int(row["output_tokens"] or 0)
                    + int(row["cache_read_tokens"] or 0)
                    + int(row["cache_creation_tokens"] or 0)
                )
                if tokens <= 0:
                    continue
                app = str(row["app_type"] or "unknown")
                client = registry.canonical(app)
                pid = str(row["provider_id"] or "")
                provider = PROVIDER_PLACEHOLDER.get(pid) or names.get((pid, app)) or (pid or None)
                if provider == "default":
                    provider = None
                cost = row["total_cost_usd"]
                try:
                    cost = float(cost) if cost is not None else None
                except (TypeError, ValueError):
                    cost = None
                status_code = row["status_code"]
                ok = 200 <= int(status_code or 0) < 400
                latency = row["latency_ms"] or row["duration_ms"] or None
                out.append(
                    self.event(
                        client=client,
                        session_id=str(row["session_id"] or f"cc-{row['data_source'] or app}"),
                        event_key=normalize_request_id(str(row["request_id"] or "")),
                        ts_ms=ts,
                        project=None,
                        model=row["model"] or row["request_model"],
                        input_tokens=int(row["input_tokens"] or 0),
                        output_tokens=int(row["output_tokens"] or 0),
                        cache_read=int(row["cache_read_tokens"] or 0),
                        cache_write=int(row["cache_creation_tokens"] or 0),
                        cost_usd=cost,
                        provider=provider,
                        latency_ms=latency,
                        first_token_ms=row["first_token_ms"],
                        status="ok" if ok else "error",
                        source="ccswitch",
                    )
                )
            return out
        finally:
            src.close()
