"""Gemini CLI：~/.gemini/tmp/<project>/chats/session-*.json(l)

会话 JSON 的 messages[] 中 type=gemini 的消息带 tokens 对象：
`input / output / cached / thoughts`。input 含缓存命中，入库时换算成新输入 + 缓存读；
thoughts 是思考 token（计入输出计费），同时作为 reasoning 记录。
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from .. import db
from .base import Adapter, ScanResult, clean_title, iter_files, parse_iso_ms, text_of_content


def _int(value) -> int:
    try:
        n = int(value)
        return n if n > 0 else 0
    except (TypeError, ValueError):
        return 0


def _iter_messages(path: Path) -> list[dict]:
    """兼容整文件 JSON 与逐行 JSONL 两种保存形式。"""
    try:
        raw = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    try:
        doc = json.loads(raw)
        if isinstance(doc, dict):
            msgs = doc.get("messages")
            return msgs if isinstance(msgs, list) else []
    except json.JSONDecodeError:
        pass
    out: list[dict] = []
    for line in raw.splitlines():
        line = line.strip()
        if not line or ('"tokens"' not in line and '"messages"' not in line):
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(rec, dict) and isinstance(rec.get("messages"), list):
            out.extend(m for m in rec["messages"] if isinstance(m, dict))
        elif isinstance(rec, dict) and rec.get("type") == "gemini":
            out.append(rec)
    return out


class GeminiAdapter(Adapter):
    name = "gemini"
    client = "gemini"

    def available(self) -> bool:
        return (self.root / "tmp").is_dir()

    def scan(self, conn: sqlite3.Connection, force: bool = False) -> ScanResult:
        res = ScanResult()
        tmp = self.root / "tmp"
        if not tmp.is_dir():
            return res
        for path in iter_files(tmp, (".json", ".jsonl"), prefix="session-"):
            try:
                stat = path.stat()
                res.files += 1
                if not force and not db.should_scan(conn, str(path), stat.st_mtime, stat.st_size):
                    continue
                events, session = self._scan_file(path)
                res.events.extend(events)
                if session is not None:
                    res.sessions.append(session)
                db.mark_file(conn, str(path), self.name, stat.st_mtime, stat.st_size, len(events))
            except Exception as exc:
                res.errors.append(f"{path.name}: {exc}")
        return res

    def _scan_file(self, path: Path) -> tuple[list[tuple], tuple | None]:
        try:
            doc = json.loads(path.read_text(encoding="utf-8", errors="replace"))
            doc_session = doc.get("sessionId") if isinstance(doc, dict) else None
        except (OSError, json.JSONDecodeError):
            doc_session = None
        messages = _iter_messages(path)
        # 路径：<root>/tmp/<project-hash>/chats/session-*.json
        parts = path.parts
        project = parts[-4] if len(parts) >= 4 and "chats" in parts else path.parent.name
        session_id = str(doc_session or path.stem)
        out: dict[str, tuple] = {}
        title = None
        first_ts = last_ts = 0
        model_last = None
        for idx, msg in enumerate(messages):
            if not isinstance(msg, dict):
                continue
            if msg.get("type") == "user" and not title:
                title = clean_title(text_of_content(msg.get("content")))
                continue
            if msg.get("type") != "gemini":
                continue
            tokens = msg.get("tokens")
            if not isinstance(tokens, dict):
                continue
            cached = _int(tokens.get("cached"))
            raw_in = _int(tokens.get("input"))
            out_tok = _int(tokens.get("output"))
            thoughts = _int(tokens.get("thoughts"))
            fresh_in = max(0, raw_in - cached)
            if fresh_in + out_tok + thoughts + cached <= 0:
                continue
            ts = parse_iso_ms(str(msg.get("timestamp") or ""))
            if not ts:
                ts = int(path.stat().st_mtime * 1000)
            mid = str(msg.get("id") or f"{session_id}:{idx}:{ts}")
            model = str(msg.get("model") or "gemini").strip() or "gemini"
            out[mid] = self.event(
                client=self.client,
                session_id=session_id,
                event_key=mid,
                ts_ms=ts,
                project=str(project)[:40] if project else None,
                model=model,
                input_tokens=fresh_in,
                output_tokens=out_tok + thoughts,
                cache_read=cached,
                reasoning=thoughts,
                provider="Google Gemini",
                source="gemini",
            )
            first_ts = min(first_ts, ts) if first_ts else ts
            last_ts = max(last_ts, ts) if last_ts else ts
            model_last = model
        session = None
        if out:
            session = self.session(
                client=self.client,
                session_id=session_id,
                title=title,
                project=str(project)[:40] if project else None,
                model=model_last,
                first_ts=first_ts,
                last_ts=last_ts,
                source="gemini",
                path=str(path),
            )
        return list(out.values()), session
