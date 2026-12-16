"""Kimi Code：~/.kimi-code/sessions/<workspace>/<session>/agents/<agent>/wire.jsonl

每个 agent（主代理与子代理）一条 wire 事件流。用量有两种落盘形态：
- 旧版：assistant 投影事件 `agent.message.appended` 的 `message.meta.usage`
- 新版：`context.append_loop_event` 里 `event.type == "step.end"` 的 `usage`
对应字段 `inputOther / output / inputCacheRead / inputCacheCreation`，已是新输入口径。
模型名来自此前的 `llm.request` 事件（投影里的 model 常是占位 agent-loop）。
"""

from __future__ import annotations

import json
import os
import sqlite3
from collections import deque
from pathlib import Path

from .. import db
from .base import Adapter, ScanResult, to_ms

PLACEHOLDER_MODELS = {"", "agent-loop", "unknown", "subagent"}


def _int(value) -> int:
    try:
        n = int(value)
        return n if n > 0 else 0
    except (TypeError, ValueError):
        return 0


def _real_model(value) -> str | None:
    if isinstance(value, dict):
        value = value.get("model")
    if not isinstance(value, str):
        return None
    s = value.strip()
    return s if s.lower() not in PLACEHOLDER_MODELS else None


class KimiAdapter(Adapter):
    name = "kimi"
    client = "kimi"

    def available(self) -> bool:
        return (self.root / "sessions").is_dir()

    def scan(self, conn: sqlite3.Connection, force: bool = False) -> ScanResult:
        res = ScanResult()
        sessions_root = self.root / "sessions"
        if not sessions_root.is_dir():
            return res
        merged: dict[tuple[str, str], tuple] = {}
        meta: dict[str, dict] = {}
        for path in self._wire_files(sessions_root):
            try:
                stat = path.stat()
                res.files += 1
                if not force and not db.should_scan(conn, str(path), stat.st_mtime, stat.st_size):
                    continue
                added = self._scan_file(path, merged, meta)
                db.mark_file(conn, str(path), self.name, stat.st_mtime, stat.st_size, added)
            except Exception as exc:
                res.errors.append(f"{path.parent.name}/wire.jsonl: {exc}")
        res.events.extend(merged.values())
        for sid, info in meta.items():
            if info.get("events", 0) <= 0:
                continue
            res.sessions.append(
                self.session(
                    client=self.client,
                    session_id=sid,
                    title=info.get("title"),
                    project=info.get("project"),
                    model=info.get("model"),
                    first_ts=info.get("first_ts"),
                    last_ts=info.get("last_ts"),
                    source="kimi",
                    path=info.get("path"),
                )
            )
        return res

    @staticmethod
    def _wire_files(sessions_root: Path) -> list[Path]:
        out: list[Path] = []
        try:
            workspaces = [p for p in sessions_root.iterdir() if p.is_dir()]
        except OSError:
            return out
        for ws in workspaces:
            try:
                sessions = [p for p in ws.iterdir() if p.is_dir()]
            except OSError:
                continue
            for sess in sessions:
                agents_dir = sess / "agents"
                for dirpath, _dirs, names in os.walk(agents_dir, onerror=lambda _e: None):
                    if "wire.jsonl" in names:
                        out.append(Path(dirpath) / "wire.jsonl")
        return out

    def _scan_file(self, path: Path, merged: dict[tuple[str, str], tuple], meta: dict[str, dict]) -> int:
        try:
            rel = path.relative_to(self.root / "sessions")
            parts = rel.parts
            workspace = parts[0] if len(parts) >= 4 else ""
            session_id = parts[1] if len(parts) >= 4 else path.parent.parent.parent.name
            agent = path.parent.name
        except (ValueError, IndexError):
            workspace, session_id, agent = "", path.parent.parent.parent.name, path.parent.name

        records: list[dict] = []
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if '"time"' not in line:
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(rec, dict):
                    continue
                if rec.get("agentId") is not None and str(rec.get("agentId")) != agent:
                    continue
                records.append(rec)

        models: deque[str] = deque()
        timings: dict[str, tuple[int | None, int | None]] = {}
        usage_by_mid: dict[str, dict] = {}
        order: list[str] = []
        title = None

        for rec in records:
            rtype = rec.get("type")
            if rtype == "llm.request":
                m = _real_model(rec.get("model"))
                if m:
                    models.append(m)
                continue
            if rtype == "context.append_loop_event":
                raw_event = rec.get("event")
                event: dict = raw_event if isinstance(raw_event, dict) else {}
                etype = event.get("type")
                if etype == "step.end":
                    mid = event.get("messageId") or event.get("uuid")
                    if mid:
                        first = event.get("llmFirstTokenLatencyMs")
                        stream = event.get("llmStreamDurationMs")
                        timings[str(mid)] = (
                            int(first) if isinstance(first, (int, float)) else None,
                            int(stream) if isinstance(stream, (int, float)) else None,
                        )
                        if isinstance(event.get("usage"), dict):
                            usage_by_mid[str(mid)] = {
                                "usage": event["usage"],
                                "time": rec.get("time"),
                                "model": None,
                            }
                            order.append(str(mid))
                continue
            if rtype in ("agent.message.appended", "human.agent.message.appended", "human.user.message.appended"):
                raw_msg = rec.get("message")
                msg: dict = raw_msg if isinstance(raw_msg, dict) else {}
                raw_inner = msg.get("message")
                inner: dict = raw_inner if isinstance(raw_inner, dict) else {}
                if inner.get("role") == "user" and not title:
                    content = inner.get("content")
                    if isinstance(content, str):
                        title = content
                    elif isinstance(content, list):
                        for b in content:
                            if isinstance(b, dict) and b.get("text"):
                                title = str(b["text"])
                                break
                raw_meta = msg.get("meta")
                meta_obj: dict = raw_meta if isinstance(raw_meta, dict) else {}
                usage = meta_obj.get("usage")
                if not isinstance(usage, dict):
                    continue
                mid = meta_obj.get("messageId") or rec.get("uuid")
                if not mid:
                    continue
                model_hint = _real_model(meta_obj.get("model"))
                entry = usage_by_mid.get(str(mid))
                if entry is None:
                    usage_by_mid[str(mid)] = {"usage": usage, "time": rec.get("time"), "model": model_hint}
                    order.append(str(mid))
                elif model_hint and not entry.get("model"):
                    entry["model"] = model_hint
                continue

        info = meta.setdefault(session_id, {"path": str(path)})
        if title:
            clean = " ".join(title.split())[:120]
            if clean and not clean.startswith("<"):
                info["title"] = info.get("title") or clean
        before = len(merged)
        for mid in order:
            entry = usage_by_mid[mid]
            usage = entry["usage"]
            inp = _int(usage.get("inputOther"))
            out = _int(usage.get("output"))
            cr = _int(usage.get("inputCacheRead"))
            cw = _int(usage.get("inputCacheCreation"))
            if inp + out + cr + cw <= 0:
                continue
            ts = to_ms(entry.get("time"))
            if not ts:
                continue
            model = entry.get("model") or (models.popleft() if models else None)
            first, stream = timings.get(mid, (None, None))
            latency = first + stream if first is not None and stream is not None else None
            key = (session_id, mid)
            if key in merged:
                continue
            merged[key] = self.event(
                client=self.client,
                session_id=session_id,
                event_key=mid,
                ts_ms=ts,
                project=workspace[:40] if workspace else None,
                model=model,
                input_tokens=inp,
                output_tokens=out,
                cache_read=cr,
                cache_write=cw,
                latency_ms=latency,
                first_token_ms=first,
                provider="Kimi",
                source="kimi",
            )
            info["events"] = info.get("events", 0) + 1
            info["first_ts"] = min(info["first_ts"], ts) if info.get("first_ts") else ts
            info["last_ts"] = max(info["last_ts"], ts) if info.get("last_ts") else ts
            info["model"] = model or info.get("model")
        return len(merged) - before
