"""WorkBuddy 数据源。

两路互补：
1. 会话 JSONL（`~/.workbuddy/projects/**/*.jsonl`）：每次模型请求结束时把
   `providerData.rawUsage`（OpenAI 口径）写在 assistant message / function_call 上，
   可精确到每一次调用；子代理在 `<session>/subagents/*.jsonl`，靠事件 id 去重。
   `rawUsage.credit` 是 WorkBuddy 积分，不是美元，单独记在 credits 字段。
2. workbuddy.db → session_usage：会话级快照（used/size/credit_json），
   写入 credit_snapshot（覆盖语义），绝不放进 usage_event 累加。
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from .. import db
from .base import (
    Adapter,
    ScanResult,
    clean_title,
    iter_files,
    short_project,
    text_of_content,
    to_ms,
)


def _num(value) -> int:
    try:
        n = int(float(value))
        return n if n > 0 else 0
    except (TypeError, ValueError):
        return 0


def _pick(raw: dict, *keys: str) -> int:
    for k in keys:
        if k in raw:
            n = _num(raw.get(k))
            if n:
                return n
    return 0


class WorkbuddyAdapter(Adapter):
    """会话级 credit 快照（workbuddy.db）。"""

    name = "workbuddy"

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
            rows = self._read()
            res.credits.extend(rows)
            db.mark_file(conn, str(self.root), self.name, stat.st_mtime, stat.st_size, len(rows))
        except Exception as exc:
            res.errors.append(f"workbuddy.db: {exc}")
        return res

    def _read(self) -> list[tuple]:
        uri = f"file:{self.root.as_posix()}?mode=ro"
        osc = sqlite3.connect(uri, uri=True, timeout=3)
        osc.row_factory = sqlite3.Row
        try:
            out: list[tuple] = []
            cur = osc.execute(
                """SELECT su.session_id, su.used, su.size, su.updated_at, su.credit_json,
                          s.cwd, s.model
                   FROM session_usage su
                   LEFT JOIN sessions s ON s.id = su.session_id"""
            )
            for row in cur:
                credits = None
                detail = None
                raw = row["credit_json"]
                if raw:
                    try:
                        parsed = json.loads(raw)
                        if isinstance(parsed, dict) and parsed:
                            credits = float(sum(v for v in parsed.values() if isinstance(v, (int, float))))
                            detail = raw
                    except (json.JSONDecodeError, TypeError, ValueError):
                        pass
                out.append(
                    (
                        self.name,
                        row["session_id"],
                        to_ms(row["updated_at"]) or 0,
                        short_project(row["cwd"]),
                        row["model"],
                        int(row["used"] or 0),
                        int(row["size"] or 0),
                        credits,
                        detail,
                    )
                )
            return out
        finally:
            osc.close()


class WorkbuddyTranscriptAdapter(Adapter):
    """逐次调用的会话 JSONL。"""

    name = "workbuddy-jsonl"
    client = "workbuddy"

    def scan(self, conn: sqlite3.Connection, force: bool = False) -> ScanResult:
        res = ScanResult()
        if not self.available():
            return res
        events: dict[tuple[str, str], tuple] = {}
        sessions: dict[str, dict] = {}
        for path in iter_files(self.root, (".jsonl",)):
            try:
                stat = path.stat()
                res.files += 1
                if not force and not db.should_scan(conn, str(path), stat.st_mtime, stat.st_size):
                    continue
                added = self._scan_file(path, events, sessions)
                db.mark_file(conn, str(path), self.name, stat.st_mtime, stat.st_size, added)
            except Exception as exc:
                res.errors.append(f"{path.name}: {exc}")

        res.events.extend(events.values())
        for sid, info in sessions.items():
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
                    source="workbuddy-jsonl",
                    path=info.get("path"),
                )
            )
        return res

    def _scan_file(self, path: Path, events: dict[tuple[str, str], tuple], sessions: dict[str, dict]) -> int:
        fallback_session = path.stem
        before = len(events)
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if (
                    '"rawUsage"' not in line
                    and '"ai-title"' not in line
                    and '"usage":' not in line
                    and not ('"type":"message"' in line and ('"role":"user"' in line or '"role":"assistant"' in line))
                    and not ('"type": "message"' in line and ('"role": "user"' in line or '"role": "assistant"' in line))
                ):
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(rec, dict):
                    continue
                kind = rec.get("type")
                sid = str(rec.get("sessionId") or fallback_session)
                info = sessions.setdefault(sid, {"path": str(path)})
                if kind == "ai-title":
                    title = clean_title(rec.get("aiTitle"))
                    if title:
                        info["title"] = title
                    info["project"] = info.get("project") or short_project(rec.get("cwd"))
                    continue
                if kind == "message" and rec.get("role") == "user" and not info.get("title"):
                    content = rec.get("content")
                    text = text_of_content(content)
                    if not text and isinstance(content, str) and content.lstrip().startswith("["):
                        try:
                            text = text_of_content(json.loads(content))
                        except (json.JSONDecodeError, TypeError):
                            text = content
                    if "</system-reminder>" in text:
                        text = text.split("</system-reminder>")[-1]
                    title = clean_title(text)
                    if title and not title.startswith(("OS Version", "<")):
                        info["title"] = title
                    info["project"] = info.get("project") or short_project(rec.get("cwd"))
                    continue
                if kind == "model-usage":
                    continue  # 与 message/function_call 重复的投影记录
                pd = rec.get("providerData")
                if not isinstance(pd, dict):
                    continue
                raw = pd.get("rawUsage") if isinstance(pd.get("rawUsage"), dict) else None
                usage = pd.get("usage") if isinstance(pd.get("usage"), dict) else None
                if raw is None and usage is None:
                    continue
                identity = rec.get("id") or pd.get("messageId")
                if not identity:
                    continue
                ts = to_ms(rec.get("timestamp")) or int(path.stat().st_mtime * 1000)
                model = pd.get("model") or pd.get("requestModelName")
                if isinstance(model, str) and model.strip().lower() in ("auto", ""):
                    model = None
                cwd = rec.get("cwd")

                if raw is not None:
                    prompt = _num(raw.get("prompt_tokens")) or _num(raw.get("input_tokens")) or _num(raw.get("inputTokens"))
                    output = _num(raw.get("completion_tokens")) or _num(raw.get("output_tokens")) or _num(raw.get("outputTokens"))
                    details = raw.get("completion_tokens_details") if isinstance(raw.get("completion_tokens_details"), dict) else {}
                    reasoning = _num(raw.get("completion_thinking_tokens")) or _num(details.get("reasoning_tokens"))
                    cache_read = _pick(raw, "prompt_cache_hit_tokens", "cache_read_input_tokens")
                    if not cache_read:
                        pd_detail = raw.get("prompt_tokens_details") if isinstance(raw.get("prompt_tokens_details"), dict) else {}
                        cache_read = _pick(raw, "cached_tokens") or _num(pd_detail.get("cached_tokens"))
                    cache_write = _pick(raw, "prompt_cache_write_tokens", "cache_creation_input_tokens")
                    credits = raw.get("credit") if isinstance(raw.get("credit"), (int, float)) else None
                else:
                    assert usage is not None
                    prompt = _pick(usage, "input_tokens", "inputTokens", "prompt_tokens", "promptTokens")
                    output = _pick(usage, "output_tokens", "outputTokens", "completion_tokens", "completionTokens")
                    cache_read = _pick(
                        usage, "cache_read_input_tokens", "cacheReadInputTokens", "cacheReadTokens", "cached_tokens",
                    )
                    cache_write = _pick(
                        usage, "cache_creation_input_tokens", "cacheWriteTokens", "cache_write_input_tokens",
                    )
                    details = usage.get("completion_tokens_details") if isinstance(usage.get("completion_tokens_details"), dict) else {}
                    reasoning = _num(usage.get("thinking_tokens")) or _num(details.get("reasoning_tokens"))
                    credits = usage.get("credit") if isinstance(usage.get("credit"), (int, float)) else None

                fresh_in = max(0, prompt - cache_read - cache_write)
                if fresh_in + output + cache_read + cache_write <= 0:
                    continue
                row = self.event(
                    client=self.client,
                    session_id=sid,
                    event_key=str(identity),
                    ts_ms=ts,
                    project=short_project(cwd),
                    model=str(model) if model else None,
                    input_tokens=fresh_in,
                    output_tokens=output,
                    cache_read=cache_read,
                    cache_write=cache_write,
                    reasoning=reasoning,
                    credits=credits,
                    provider="WorkBuddy",
                    source="workbuddy-jsonl",
                )
                key = (sid, str(identity))
                if key not in events:
                    events[key] = row
                    info["events"] = info.get("events", 0) + 1
                info["first_ts"] = min(info["first_ts"], ts) if info.get("first_ts") else ts
                info["last_ts"] = max(info["last_ts"], ts) if info.get("last_ts") else ts
                info["project"] = info.get("project") or short_project(cwd)
                info["model"] = info.get("model") or (str(model) if model else None)
        return len(events) - before
