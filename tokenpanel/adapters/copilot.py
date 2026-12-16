"""GitHub Copilot CLI：~/.copilot/session-state/<session>/events.jsonl

每次模型调用的用量记录在 `session.usage_record` 事件里：
- `inputTokens` 含缓存读/写；有 `copilotUsage.tokenDetails` 时取其中细分的 input 作为新输入。
- `duration`（毫秒）与 `timeToFirstTokenMs` 给出速度与首字延迟。
- 旧版 CLI 不写该事件，会话不做估算。
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from .. import db
from .base import Adapter, ScanResult, clean_title, parse_iso_ms, text_of_content, to_ms


def _int(value) -> int:
    try:
        n = int(float(value))
        return n if n > 0 else 0
    except (TypeError, ValueError):
        return 0


class CopilotAdapter(Adapter):
    name = "copilot"
    client = "copilot"

    def available(self) -> bool:
        return self.root.is_dir()

    def scan(self, conn: sqlite3.Connection, force: bool = False) -> ScanResult:
        res = ScanResult()
        if not self.available():
            return res
        try:
            entries = [p for p in self.root.iterdir() if p.is_dir()]
        except OSError:
            return res
        for entry in entries:
            path = entry / "events.jsonl"
            if not path.is_file():
                continue
            try:
                stat = path.stat()
                res.files += 1
                if not force and not db.should_scan(conn, str(path), stat.st_mtime, stat.st_size):
                    continue
                events, session = self._scan_file(path, entry.name)
                res.events.extend(events)
                if session is not None:
                    res.sessions.append(session)
                db.mark_file(conn, str(path), self.name, stat.st_mtime, stat.st_size, len(events))
            except Exception as exc:
                res.errors.append(f"{entry.name}/events.jsonl: {exc}")
        return res

    def _scan_file(self, path: Path, session_id: str) -> tuple[list[tuple], tuple | None]:
        out: dict[str, tuple] = {}
        selected_model: str | None = None
        title: str | None = None
        first_ts = last_ts = 0
        model_last = None
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if (
                    "usage_record" not in line
                    and "selectedModel" not in line
                    and "model_change" not in line
                    and "user.message" not in line
                ):
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(rec, dict):
                    continue
                etype = rec.get("type")
                raw_data = rec.get("data")
                data: dict = raw_data if isinstance(raw_data, dict) else {}
                if etype in ("session.start", "session.resume"):
                    if data.get("selectedModel"):
                        selected_model = str(data["selectedModel"])
                    continue
                if etype == "session.model_change":
                    if data.get("newModel"):
                        selected_model = str(data["newModel"])
                    continue
                if etype == "user.message" and not title:
                    title = clean_title(text_of_content(data.get("content")))
                    continue
                if etype != "session.usage_record":
                    continue
                usage = data.get("usage")
                if not isinstance(usage, dict):
                    continue
                ids = rec.get("id") or rec.get("uuid")
                if not ids:
                    continue
                ts = parse_iso_ms(str(rec.get("timestamp") or "")) or to_ms(rec.get("timestamp"))
                if not ts:
                    continue

                details: dict[str, int] = {}
                raw_cop = usage.get("copilotUsage")
                cop: dict = raw_cop if isinstance(raw_cop, dict) else {}
                for item in cop.get("tokenDetails") or []:
                    if isinstance(item, dict) and item.get("tokenType"):
                        details[str(item["tokenType"])] = _int(item.get("tokenCount"))
                cache_read = details.get("cache_read", _int(usage.get("cacheReadTokens")))
                cache_write = details.get("cache_write", _int(usage.get("cacheWriteTokens")))
                output = details.get("output", _int(usage.get("outputTokens")))
                raw_input = _int(usage.get("inputTokens"))
                input_fresh = details["input"] if "input" in details else max(0, raw_input - cache_read - cache_write)
                if input_fresh + output + cache_read + cache_write <= 0:
                    continue
                model = str(usage.get("model") or selected_model or "").strip() or None
                if model and "/" in model and selected_model and model == selected_model.rsplit("/", 1)[-1]:
                    model = selected_model
                first = usage.get("timeToFirstTokenMs")
                row = self.event(
                    client=self.client,
                    session_id=session_id,
                    event_key=str(ids),
                    ts_ms=ts,
                    project=None,
                    model=model,
                    input_tokens=input_fresh,
                    output_tokens=output,
                    cache_read=cache_read,
                    cache_write=cache_write,
                    latency_ms=usage.get("duration"),
                    first_token_ms=int(float(first)) if isinstance(first, (int, float)) and first > 0 else None,
                    provider="GitHub Copilot",
                    source="copilot",
                )
                out[str(ids)] = row
                first_ts = min(first_ts, ts) if first_ts else ts
                last_ts = max(last_ts, ts) if last_ts else ts
                model_last = model or model_last

        session = None
        if out:
            session = self.session(
                client=self.client,
                session_id=session_id,
                title=title,
                model=model_last,
                first_ts=first_ts,
                last_ts=last_ts,
                source="copilot",
                path=str(path),
            )
        return list(out.values()), session
