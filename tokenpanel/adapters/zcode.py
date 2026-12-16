"""ZCode：~/.zcode/cli/db/db.sqlite → model_usage 表

每行是一条已完成的模型请求：token 分项、耗时、首字延迟、状态、供应商与模型。
ZCode 的 input_tokens 是「总输入」（含缓存读写），入库时换算成新输入 + 缓存分项。
数据库是 WAL 模式，新写入可能先在 -wal 里，所以指纹同时看两者。
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from .. import db
from .base import Adapter, ScanResult, short_project, to_ms

STATUS_MAP = {"completed": "ok", "error": "error", "cancelled": "cancelled"}


class ZcodeAdapter(Adapter):
    name = "zcode"

    def available(self) -> bool:
        return self.root.exists() and self.root.is_file()

    def _stat_key(self) -> tuple[float, int]:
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
            events, sessions = self._read()
            res.events.extend(events)
            res.sessions.extend(sessions)
            db.mark_file(conn, str(self.root), self.name, mtime, size, len(events))
        except Exception as exc:
            res.errors.append(f"zcode db.sqlite: {exc}")
        return res

    def _read(self) -> tuple[list[tuple], list[tuple]]:
        uri = f"file:{self.root.as_posix()}?mode=ro"
        src = sqlite3.connect(uri, uri=True, timeout=3)
        src.row_factory = sqlite3.Row
        try:
            tables = {r[0] for r in src.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if "model_usage" not in tables:
                return [], []
            sessions: dict[str, sqlite3.Row] = {}
            if "session" in tables:
                for r in src.execute("SELECT id, directory, title, time_created, time_updated FROM session"):
                    sessions[str(r["id"])] = r

            events: list[tuple] = []
            meta: dict[str, dict] = {}
            for row in src.execute(
                """SELECT id, session_id, started_at, completed_at, duration_ms, time_to_first_token_ms,
                          status, provider_id, model_id,
                          input_tokens, output_tokens, reasoning_tokens,
                          cache_read_input_tokens, cache_creation_input_tokens
                   FROM model_usage"""
            ):
                status = STATUS_MAP.get(str(row["status"]), str(row["status"] or "ok"))
                if status not in ("ok", "error", "cancelled"):
                    continue  # running 等未完成行
                raw_in = int(row["input_tokens"] or 0)
                out = int(row["output_tokens"] or 0)
                cr = int(row["cache_read_input_tokens"] or 0)
                cw = int(row["cache_creation_input_tokens"] or 0)
                reasoning = int(row["reasoning_tokens"] or 0)
                if raw_in + out + cr + cw <= 0:
                    continue
                fresh = max(0, raw_in - cr - cw)
                ts = to_ms(row["started_at"]) or to_ms(row["completed_at"]) or 0
                if not ts:
                    continue
                sid = str(row["session_id"] or "(unknown)")
                sess = sessions.get(sid)
                directory = sess["directory"] if sess is not None else None
                project = short_project(directory)
                latency = row["duration_ms"]
                if (not latency or latency <= 0) and row["completed_at"] and row["started_at"]:
                    latency = max(0, int(row["completed_at"]) - int(row["started_at"]))
                provider = str(row["provider_id"] or "")
                if provider.startswith("account:"):
                    provider = provider[len("account:"):]
                model = str(row["model_id"] or "") or None
                events.append(
                    self.event(
                        client=self.name,
                        session_id=sid,
                        event_key=str(row["id"]),
                        ts_ms=ts,
                        project=project,
                        model=model,
                        input_tokens=fresh,
                        output_tokens=out,
                        cache_read=cr,
                        cache_write=cw,
                        reasoning=reasoning,
                        provider=provider or None,
                        latency_ms=latency,
                        first_token_ms=row["time_to_first_token_ms"],
                        status=status,
                        source="zcode",
                    )
                )
                info = meta.setdefault(sid, {"project": project, "model": model, "first": ts, "last": ts})
                info["first"] = min(info["first"], ts)
                info["last"] = max(info["last"], ts)
                info["model"] = info["model"] or model
                info["project"] = info["project"] or project

            session_rows = []
            for sid, info in meta.items():
                sess = sessions.get(sid)
                title = str(sess["title"]).strip() if sess is not None and sess["title"] else None
                session_rows.append(
                    self.session(
                        client=self.name,
                        session_id=sid,
                        title=title,
                        project=info["project"],
                        model=info["model"],
                        first_ts=info["first"],
                        last_ts=info["last"],
                        source="zcode",
                    )
                )
            return events, session_rows
        finally:
            src.close()
