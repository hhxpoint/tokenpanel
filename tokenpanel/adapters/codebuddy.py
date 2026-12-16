"""CodeBuddy 用量采集：CodeBuddy Code（CLI 转录）+ CodeBuddy IDE 插件历史。

CLI 转录：`<config>/projects/<project>/<session>.jsonl`（子代理在 <session>/subagents/）。
每条模型请求的 usage 写在结束该 step 的记录上（assistant message 或 function_call）：
`providerData.rawUsage` 是 OpenAI 口径（prompt_tokens 含缓存命中），换算成新输入 + 缓存分项。

IDE 插件：`<localappdata>/CodeBuddyExtension/Data/<account>/<IDE>/<account>/history/<workspace>/<conversation>/index.json`
的 `requests[]`，只导入 state=complete 的请求；inputTokens 含缓存命中与写入，同样扣减。
`credit` 是 CodeBuddy 积分，不是美元，只记在 credits 字段。
"""

from __future__ import annotations

import json
import os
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
from .workbuddy import _num, _pick


class CodebuddyAdapter(Adapter):
    """CodeBuddy Code（CLI）。root 为配置目录（含 projects/）。"""

    name = "codebuddy"
    client = "codebuddy"

    def __init__(self, root: Path):
        super().__init__(root)
        self.projects = self.root / "projects"

    def available(self) -> bool:
        return self.projects.is_dir()

    def scan(self, conn: sqlite3.Connection, force: bool = False) -> ScanResult:
        res = ScanResult()
        if not self.available():
            return res
        events: dict[tuple[str, str], tuple] = {}
        sessions: dict[str, dict] = {}
        for path in iter_files(self.projects, (".jsonl",)):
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
                    source="codebuddy-jsonl",
                    path=info.get("path"),
                )
            )
        return res

    def _scan_file(self, path: Path, events: dict[tuple[str, str], tuple], sessions: dict[str, dict]) -> int:
        before = len(events)
        # 子代理：<projects>/<project>/<session>/subagents/<file>.jsonl → 归到父会话
        sid_default = path.parent.parent.name if path.parent.name == "subagents" else path.stem
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if '"providerData"' not in line:
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(rec, dict):
                    continue
                pd = rec.get("providerData")
                if not isinstance(pd, dict):
                    continue
                raw = pd.get("rawUsage") if isinstance(pd.get("rawUsage"), dict) else None
                usage = pd.get("usage") if isinstance(pd.get("usage"), dict) else None
                if raw is None and usage is None:
                    continue
                # 只有 assistant message 与 function_call 记账
                rtype = rec.get("type")
                if rtype not in (None, "message", "function_call"):
                    continue
                session_id = str(rec.get("sessionId") or sid_default)
                info = sessions.setdefault(session_id, {"path": str(path)})
                ts = to_ms(rec.get("timestamp")) or int(path.stat().st_mtime * 1000)
                cwd = rec.get("cwd")

                if raw is not None:
                    prompt = _num(raw.get("prompt_tokens")) or _num(raw.get("input_tokens"))
                    output = _num(raw.get("completion_tokens")) or _num(raw.get("output_tokens"))
                    cache_read = _pick(raw, "prompt_cache_hit_tokens", "cache_read_input_tokens")
                    if not cache_read:
                        det = raw.get("prompt_tokens_details") if isinstance(raw.get("prompt_tokens_details"), dict) else {}
                        cache_read = _num(det.get("cached_tokens")) or _num(raw.get("cached_tokens"))
                    cache_write = _pick(raw, "prompt_cache_write_tokens", "cache_creation_input_tokens")
                    details = raw.get("completion_tokens_details") if isinstance(raw.get("completion_tokens_details"), dict) else {}
                    reasoning = _num(raw.get("completion_thinking_tokens")) or _num(details.get("reasoning_tokens"))
                    credits = raw.get("credit") if isinstance(raw.get("credit"), (int, float)) else None
                else:
                    assert usage is not None
                    prompt = _pick(usage, "inputTokens", "input_tokens", "prompt_tokens")
                    output = _pick(usage, "outputTokens", "output_tokens", "completion_tokens")
                    cache_read = _pick(usage, "cacheReadTokens", "cache_read_input_tokens", "cached_tokens")
                    cache_write = _pick(usage, "cacheWriteTokens", "cache_creation_input_tokens")
                    reasoning = _num(usage.get("reasoningTokens")) or _num(usage.get("thinking_tokens"))
                    credits = usage.get("credit") if isinstance(usage.get("credit"), (int, float)) else None

                fresh_in = max(0, prompt - cache_read - cache_write)
                if fresh_in + output + cache_read + cache_write <= 0:
                    continue

                msg_id = pd.get("messageId")
                step = pd.get("stepSeq")
                if msg_id and step is not None:
                    identity = f"{msg_id}:{step}"
                elif msg_id:
                    identity = str(msg_id)
                else:
                    identity = str(rec.get("id") or "")
                if not identity:
                    continue
                model = pd.get("model") or pd.get("requestModelName")
                if isinstance(model, str) and model.strip().lower() in ("auto", ""):
                    model = None

                if rtype == "message" and rec.get("role") == "user" and not info.get("title"):
                    title = clean_title(text_of_content(rec.get("content")))
                    if title:
                        info["title"] = title

                row = self.event(
                    client=self.client,
                    session_id=session_id,
                    event_key=identity,
                    ts_ms=ts,
                    project=short_project(cwd),
                    model=str(model) if model else None,
                    input_tokens=fresh_in,
                    output_tokens=output,
                    cache_read=cache_read,
                    cache_write=cache_write,
                    reasoning=reasoning,
                    credits=credits,
                    provider="CodeBuddy",
                    source="codebuddy-jsonl",
                )
                key = (session_id, identity)
                if key in events:
                    # 同一请求的多条记录（流式/补写）取最大值合并
                    old = list(events[key])
                    for i in (6, 7, 8, 9, 10):
                        old[i] = max(int(old[i] or 0), int(row[i] or 0))
                    if row[15] is not None:
                        old[15] = max(float(old[15] or 0), float(row[15]))
                    events[key] = tuple(old)
                    continue
                events[key] = row
                info["events"] = info.get("events", 0) + 1
                info["first_ts"] = min(info["first_ts"], ts) if info.get("first_ts") else ts
                info["last_ts"] = max(info["last_ts"], ts) if info.get("last_ts") else ts
                info["project"] = info.get("project") or short_project(cwd)
                info["model"] = info.get("model") or (str(model) if model else None)
        return len(events) - before


class CodebuddyIdeAdapter(Adapter):
    """CodeBuddy IDE（含 VS Code / JetBrains 插件）历史会话 index.json。"""

    name = "codebuddy-ide"
    client = "codebuddy-ide"
    MAX_INDEX_FILES = 3000

    def available(self) -> bool:
        return self.root.is_dir()

    def scan(self, conn: sqlite3.Connection, force: bool = False) -> ScanResult:
        res = ScanResult()
        if not self.available():
            return res
        seen = 0
        # 目录结构：Data/<account>/<IDE>/<account>/history/<workspace>/<conversation>/index.json
        for history_dir in self._history_dirs():
            try:
                workspaces = [d for d in history_dir.iterdir() if d.is_dir()]
            except OSError:
                continue
            for ws in workspaces:
                try:
                    convs = [d for d in ws.iterdir() if d.is_dir()]
                except OSError:
                    continue
                for conv in convs:
                    path = conv / "index.json"
                    if not path.is_file():
                        continue
                    seen += 1
                    if seen > self.MAX_INDEX_FILES:
                        return res
                    try:
                        stat = path.stat()
                        res.files += 1
                        if not force and not db.should_scan(conn, str(path), stat.st_mtime, stat.st_size):
                            continue
                        events = self._scan_file(path)
                        res.events.extend(events)
                        db.mark_file(conn, str(path), self.name, stat.st_mtime, stat.st_size, len(events))
                    except Exception as exc:
                        res.errors.append(f"{conv.name}/index.json: {exc}")
        return res

    def _history_dirs(self) -> list[Path]:
        out: list[Path] = []
        for dirpath, dirnames, _names in os.walk(self.root, onerror=lambda _e: None):
            depth = len(Path(dirpath).relative_to(self.root).parts)
            if "history" in dirnames:
                out.append(Path(dirpath) / "history")
                dirnames[:] = []
                continue
            if depth >= 3:
                dirnames[:] = []
                continue
            dirnames[:] = [d for d in dirnames if d not in ("Cache", "Code Cache", "GPUCache", "node_modules", "logs", "Data")]
        return out

    def _scan_file(self, index_path: Path) -> list[tuple]:
        try:
            data = json.loads(index_path.read_text(encoding="utf-8", errors="replace"))
        except (OSError, json.JSONDecodeError):
            return []
        requests = data.get("requests") if isinstance(data, dict) else None
        if not isinstance(requests, list) or not requests:
            return []
        conv_dir = index_path.parent
        session_id = conv_dir.name
        project = conv_dir.parent.name if conv_dir.parent.name != "history" else None
        msg_dir = conv_dir / "messages"
        out: list[tuple] = []
        for req in requests:
            if not isinstance(req, dict) or req.get("state") != "complete":
                continue
            usage = req.get("usage")
            if not isinstance(usage, dict):
                continue
            cache_read = _num(usage.get("cacheTokens")) or _num(usage.get("cacheReadTokens"))
            cache_write = _num(usage.get("cachedWriteTokens")) or _num(usage.get("cacheWriteTokens"))
            raw_in = _num(usage.get("inputTokens")) or _num(usage.get("input_tokens"))
            out_tok = _num(usage.get("outputTokens")) or _num(usage.get("output_tokens"))
            fresh_in = max(0, raw_in - cache_read - cache_write)
            if fresh_in + out_tok + cache_read + cache_write <= 0:
                continue
            ts = to_ms(req.get("startedAt")) or 0
            if not ts:
                continue
            model = self._model_of(msg_dir, req.get("messages"), str(req.get("id") or ""))
            credits = usage.get("credit") if isinstance(usage.get("credit"), (int, float)) else None
            rid = str(req.get("id") or f"{ts}")
            out.append(
                self.event(
                    client=self.client,
                    session_id=session_id,
                    event_key=rid,
                    ts_ms=ts,
                    project=project,
                    model=model,
                    input_tokens=fresh_in,
                    output_tokens=out_tok,
                    cache_read=cache_read,
                    cache_write=cache_write,
                    credits=credits,
                    provider="CodeBuddy IDE",
                    source="codebuddy-ide",
                )
            )
        return out

    @staticmethod
    def _model_of(msg_dir: Path, message_ids, request_id: str = "") -> str | None:
        if not isinstance(message_ids, list) or not msg_dir.is_dir():
            return None
        fallback: str | None = None
        for mid in list(reversed(message_ids))[-6:]:
            if not isinstance(mid, str) or "/" in mid or "\\" in mid or ".." in mid:
                continue
            f = msg_dir / f"{mid}.json"
            try:
                rec = json.loads(f.read_text(encoding="utf-8", errors="replace"))
            except (OSError, json.JSONDecodeError):
                continue
            if not isinstance(rec, dict):
                continue
            extra = rec.get("extra")
            if isinstance(extra, str):
                try:
                    extra = json.loads(extra)
                except json.JSONDecodeError:
                    extra = {}
            if not isinstance(extra, dict):
                continue
            model = extra.get("modelId") or extra.get("model")
            if not isinstance(model, str) or not model.strip():
                continue
            model = model.strip()
            if model.startswith("custom-local:"):
                model = model[len("custom-local:"):]
            if request_id and str(extra.get("requestId") or "") == request_id:
                return model
            if fallback is None:
                fallback = model
        return fallback
