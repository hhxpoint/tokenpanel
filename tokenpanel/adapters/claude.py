"""Claude Code：~/.claude/projects/<项目>/<会话>.jsonl

一行一条消息。带 usage 的是 assistant 消息。
注意：流式响应会把同一 message.id 写成多行，usage 只在收尾那行完整，
因此按 message.id 去重并取最完整的一条，否则会重复计数。
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from .. import db
from .base import Adapter, ScanResult, clean_title, iter_files, parse_iso_ms, short_project, text_of_content


class ClaudeAdapter(Adapter):
    name = "claude"

    def scan(self, conn: sqlite3.Connection, force: bool = False) -> ScanResult:
        res = ScanResult()
        if not self.available():
            return res
        sessions: dict[str, dict] = {}
        for path in iter_files(self.root, (".jsonl",)):
            try:
                stat = path.stat()
                res.files += 1
                if not force and not db.should_scan(conn, str(path), stat.st_mtime, stat.st_size):
                    continue
                added = self._scan_file(path, res, sessions)
                db.mark_file(conn, str(path), self.name, stat.st_mtime, stat.st_size, added)
            except Exception as exc:  # 单文件失败不影响整体
                res.errors.append(f"{path.name}: {exc}")
        for sid, info in sessions.items():
            if info.get("events", 0) <= 0:
                continue
            res.sessions.append(
                self.session(
                    client=self.name,
                    session_id=sid,
                    title=info.get("title"),
                    project=info.get("project"),
                    model=info.get("model"),
                    first_ts=info.get("first_ts"),
                    last_ts=info.get("last_ts"),
                    source="claude",
                    path=info.get("path"),
                )
            )
        return res

    def _scan_file(self, path: Path, res: ScanResult, sessions: dict[str, dict]) -> int:
        best: dict[str, tuple] = {}
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if '"usage"' not in line and '"type":"user"' not in line and '"type": "user"' not in line:
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(rec, dict):
                    continue
                msg = rec.get("message")
                if not isinstance(msg, dict):
                    continue
                sid = str(rec.get("sessionId") or rec.get("session_id") or path.stem)
                cwd = rec.get("cwd")
                if rec.get("type") == "user":
                    info = sessions.setdefault(sid, {"path": str(path)})
                    if not info.get("title"):
                        title = clean_title(text_of_content(msg.get("content")))
                        if title:
                            info["title"] = title
                    info["project"] = info.get("project") or short_project(cwd)
                    continue
                usage = msg.get("usage")
                if not isinstance(usage, dict):
                    continue
                tok_sum = sum(
                    int(usage.get(k) or 0)
                    for k in (
                        "input_tokens", "output_tokens",
                        "cache_read_input_tokens", "cache_creation_input_tokens",
                    )
                )
                if tok_sum <= 0:
                    continue

                ts = parse_iso_ms(str(rec.get("timestamp") or ""))
                if ts is None:
                    continue
                key = msg.get("id") or rec.get("uuid")
                if not key:
                    continue
                key = str(key)
                detail = usage.get("output_tokens_details") or {}
                row = self.event(
                    client=self.name,
                    session_id=sid,
                    event_key=key,
                    ts_ms=ts,
                    project=short_project(cwd),
                    model=msg.get("model"),
                    input_tokens=usage.get("input_tokens") or 0,
                    output_tokens=usage.get("output_tokens") or 0,
                    cache_read=usage.get("cache_read_input_tokens") or 0,
                    cache_write=usage.get("cache_creation_input_tokens") or 0,
                    reasoning=(detail.get("thinking_tokens") if isinstance(detail, dict) else 0) or 0,
                    provider="Anthropic",
                    source="claude",
                )
                prev = best.get(key)
                # 同一 message 多次出现时取输出最完整的一行
                if prev is None or row[7] >= prev[7]:
                    best[key] = row

                info = sessions.setdefault(sid, {"path": str(path)})
                if prev is None:
                    info["events"] = info.get("events", 0) + 1
                info["first_ts"] = min(info["first_ts"], ts) if info.get("first_ts") else ts
                info["last_ts"] = max(info["last_ts"], ts) if info.get("last_ts") else ts
                info["model"] = info.get("model") or msg.get("model")
                info["project"] = info.get("project") or short_project(cwd)

        res.events.extend(best.values())
        return len(best)
