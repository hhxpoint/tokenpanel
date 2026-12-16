"""OpenCode：~/.local/share/opencode/opencode.db（SQLite）

message 表的 data 列是 JSON，assistant 消息带 tokens / cost / modelID。
数据库可能 300MB+，以只读模式打开，避免干扰正在运行的 OpenCode。
同一会话会产生大量 tokens 全为 0 的失败消息，直接跳过。
"""

from __future__ import annotations

import json
import sqlite3

from .. import db
from .base import Adapter, ScanResult, short_project, to_ms


class OpencodeAdapter(Adapter):
    name = "opencode"

    def available(self) -> bool:
        return self.root.exists() and self.root.is_file()

    def scan(self, conn: sqlite3.Connection, force: bool = False) -> ScanResult:
        res = ScanResult()
        if not self.available():
            return res
        stat = self.root.stat()
        res.files = 1
        if not force and not db.should_scan(conn, str(self.root), stat.st_mtime, stat.st_size):
            return res

        try:
            rows, sessions = self._read()
            res.events.extend(rows)
            res.sessions.extend(sessions)
            db.mark_file(conn, str(self.root), self.name, stat.st_mtime, stat.st_size, len(rows))
        except Exception as exc:
            res.errors.append(f"opencode.db: {exc}")
        return res

    def _read(self) -> tuple[list[tuple], list[tuple]]:
        uri = f"file:{self.root.as_posix()}?mode=ro"
        osc = sqlite3.connect(uri, uri=True, timeout=3)
        osc.row_factory = sqlite3.Row
        try:
            dirs: dict[str, str | None] = {}
            titles: dict[str, str | None] = {}
            tables = {r[0] for r in osc.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if "session" in tables:
                cols = {r[1] for r in osc.execute("PRAGMA table_info(session)")}
                title_col = "title" if "title" in cols else "NULL"
                for r in osc.execute(f"SELECT id, directory, {title_col} AS title FROM session"):
                    dirs[r["id"]] = r["directory"]
                    titles[r["id"]] = r["title"]

            out: list[tuple] = []
            sessions: dict[str, dict] = {}
            cur = osc.execute(
                "SELECT id, session_id, time_created, data FROM message "
                "WHERE data LIKE '%\"tokens\"%'"
            )
            for row in cur:
                try:
                    data = json.loads(row["data"])
                except (json.JSONDecodeError, TypeError):
                    continue
                if not isinstance(data, dict):
                    continue
                tokens = data.get("tokens") or {}
                if not isinstance(tokens, dict):
                    continue
                cache = tokens.get("cache") or {}
                inp = int(tokens.get("input") or 0)
                outp = int(tokens.get("output") or 0)
                cr = int(cache.get("read") or 0)
                cw = int(cache.get("write") or 0)
                rea = int(tokens.get("reasoning") or 0)
                if inp + outp + cr + cw <= 0:
                    continue  # 失败或空消息

                model = data.get("modelID")
                provider = data.get("providerID")
                sid = row["session_id"]
                ts = to_ms(row["time_created"]) or 0
                raw_cost = data.get("cost")
                cost = float(raw_cost) if isinstance(raw_cost, (int, float)) else None
                out.append(
                    self.event(
                        client=self.name,
                        session_id=sid,
                        event_key=row["id"],
                        ts_ms=ts,
                        project=short_project(dirs.get(sid)),
                        model=(f"{provider}/{model}" if provider and model else model),
                        input_tokens=inp,
                        output_tokens=outp,
                        cache_read=cr,
                        cache_write=cw,
                        reasoning=rea,
                        cost_usd=cost,
                        provider=str(provider) if provider else None,
                        source="opencode",
                    )
                )
                info = sessions.setdefault(sid, {"path": str(self.root), "events": 0})
                info["events"] += 1
                info["first_ts"] = min(info["first_ts"], ts) if info.get("first_ts") else ts
                info["last_ts"] = max(info["last_ts"], ts) if info.get("last_ts") else ts
                info["model"] = info.get("model") or (f"{provider}/{model}" if provider and model else model)
                info["project"] = info.get("project") or short_project(dirs.get(sid))
                info["title"] = info.get("title") or titles.get(sid)

            session_rows = [
                self.session(
                    client=self.name,
                    session_id=sid,
                    title=info.get("title"),
                    project=info.get("project"),
                    model=info.get("model"),
                    first_ts=info.get("first_ts"),
                    last_ts=info.get("last_ts"),
                    source="opencode",
                    path=info.get("path"),
                )
                for sid, info in sessions.items()
            ]
            return out, session_rows
        finally:
            osc.close()
