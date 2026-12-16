"""Qoder（国内版 ~/.qoder-cn / 国际版 ~/.qoder）逐次调用采集。

Qoder 的 assistant 消息沿用 Anthropic 形状的 usage：
- 大多数账号的 token 字段会被置零，但每条请求都记录 `credits`（积分消耗）——
  这是 Qoder 订阅计费的真实口径，单独作为积分指标展示，不冒充美元。
- 自定义模型 / 部分版本会在 usage 里写入真实 token（input/output/cache 读写）。
- 流式响应会把同一个 message.id 写成多份快照，按身份取各字段最大值合并。
- 子代理转录位于 <session>/subagents/ 下，sessionId 与父会话相同，靠同一身份去重。

这是 CC Switch 目前没有覆盖的客户端（它只读 Qoder 的 provider 配置）。
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from .. import db
from .base import (
    Adapter,
    ScanResult,
    clean_title,
    iter_files,
    parse_iso_ms,
    short_project,
    text_of_content,
    to_ms,
)

INPUT_FRESH = "fresh"
INPUT_TOTAL = "total"


def _providers_protocol(config_dir: Path) -> dict[str, str]:
    """读取 settings.json 里的自定义 provider 协议（只取 protocol 字段）。"""
    out: dict[str, str] = {}
    try:
        raw = (config_dir / "settings.json").read_text(encoding="utf-8-sig", errors="replace")
        data = json.loads(raw)
    except (OSError, json.JSONDecodeError):
        return out
    providers = data.get("providers") if isinstance(data, dict) else None
    if isinstance(providers, dict):
        for pid, conf in providers.items():
            if isinstance(conf, dict) and conf.get("protocol"):
                out[str(pid)] = str(conf["protocol"]).lower()
    return out


def _int(value) -> int:
    try:
        n = int(value)
        return n if n > 0 else 0
    except (TypeError, ValueError):
        return 0


def _float(value) -> float | None:
    try:
        f = float(value)
        return f if f > 0 else None
    except (TypeError, ValueError):
        return None


class QoderAdapter(Adapter):
    name = "qoder"
    source = "qoder"
    edition = "Qoder"
    default_provider_label = "Qoder"

    def __init__(self, root: Path):
        super().__init__(root)
        self.root = Path(root)
        self.projects = self.root if self.root.name == "projects" else self.root / "projects"

    def available(self) -> bool:
        return self.projects.exists()

    def unavailable_reason(self) -> str:
        if not self.projects.exists():
            return f"未找到 {self.projects}"
        return super().unavailable_reason()

    def scan(self, conn: sqlite3.Connection, force: bool = False) -> ScanResult:
        res = ScanResult()
        if not self.available():
            return res
        protocols = _providers_protocol(self.root if self.projects != self.root else self.root.parent)
        merged: dict[tuple[str, str], dict[str, Any]] = {}
        sessions: dict[str, dict] = {}

        for path in iter_files(self.projects, (".jsonl",)):
            try:
                stat = path.stat()
                res.files += 1
                if not force and not db.should_scan(conn, str(path), stat.st_mtime, stat.st_size):
                    continue
                added = self._scan_file(path, merged, sessions, protocols)
                db.mark_file(conn, str(path), self.name, stat.st_mtime, stat.st_size, added)
            except Exception as exc:  # 单文件失败不影响整体
                res.errors.append(f"{path.name}: {exc}")

        for rec in merged.values():
            if rec["skip"]:
                continue
            inp = rec["input"]
            cr = rec["cache_read"]
            cw = rec["cache_write"]
            if rec["semantics"] == INPUT_TOTAL:
                inp = max(0, inp - cr - cw)
            if inp + rec["output"] + cr + cw <= 0 and not rec["credits"]:
                continue
            res.events.append(
                self.event(
                    client=self.name,
                    session_id=rec["session_id"],
                    event_key=rec["identity"],
                    ts_ms=rec["ts"],
                    project=rec["project"],
                    model=rec["model"],
                    input_tokens=inp,
                    output_tokens=rec["output"],
                    cache_read=cr,
                    cache_write=cw,
                    reasoning=rec["reasoning"],
                    credits=rec["credits"],
                    provider=rec["provider"],
                    source=self.source,
                )
            )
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
                    source=self.source,
                    path=info.get("path"),
                )
            )
        return res

    def _scan_file(
        self,
        path: Path,
        merged: dict[tuple[str, str], dict[str, Any]],
        sessions: dict[str, dict[str, Any]],
        protocols: dict[str, str],
    ) -> int:
        file_events = 0
        fallback_session = path.parent.name if path.parent.name != "subagents" else path.parent.parent.name
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if '"usage"' not in line and '"type": "user"' not in line and '"type":"user"' not in line:
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(rec, dict):
                    continue
                kind = rec.get("type")
                sid = str(rec.get("sessionId") or fallback_session or path.stem)
                if kind == "user":
                    info = sessions.setdefault(sid, {"path": str(path)})
                    if not info.get("title"):
                        msg = rec.get("message") or {}
                        title = clean_title(text_of_content(msg.get("content") if isinstance(msg, dict) else None))
                        if title:
                            info["title"] = title
                    continue
                if kind != "assistant" or rec.get("isApiErrorMessage") is True:
                    continue
                msg = rec.get("message")
                if not isinstance(msg, dict):
                    continue
                usage = msg.get("usage")
                if not isinstance(usage, dict):
                    continue
                identity = (
                    msg.get("id")
                    or rec.get("requestId")
                    or rec.get("uuid")
                )
                if not identity:
                    continue
                identity = str(identity)
                ts = parse_iso_ms(str(rec.get("timestamp") or "")) or to_ms(rec.get("timestamp"))
                if not ts:
                    continue

                custom = rec.get("customProviderId")
                custom = str(custom) if custom not in (None, "") else None
                raw_model = msg.get("model")
                model = str(raw_model) if raw_model else None
                if custom and model and model.startswith(f"{custom}/"):
                    model = model[len(custom) + 1 :]
                if custom:
                    protocol = protocols.get(custom, "")
                    semantics = INPUT_FRESH if protocol == "anthropic" else INPUT_TOTAL
                    provider = custom
                else:
                    semantics = INPUT_TOTAL
                    provider = self.default_provider_label

                detail = usage.get("output_tokens_details") or {}
                item: dict[str, Any] = {
                    "identity": identity,
                    "session_id": sid,
                    "ts": ts,
                    "project": short_project(rec.get("cwd")),
                    "model": model,
                    "provider": provider,
                    "semantics": semantics,
                    "input": _int(usage.get("input_tokens")),
                    "output": _int(usage.get("output_tokens")),
                    "cache_read": _int(usage.get("cache_read_input_tokens")),
                    "cache_write": _int(usage.get("cache_creation_input_tokens")),
                    "reasoning": _int(detail.get("thinking_tokens") if isinstance(detail, dict) else 0),
                    "credits": _float(usage.get("credits")),
                    "skip": False,
                }
                key = (sid, identity)
                prev = merged.get(key)
                if prev is None:
                    merged[key] = item
                    file_events += 1
                else:
                    # 流式快照：各字段取最大值，其余取有效值
                    for field in ("input", "output", "cache_read", "cache_write", "reasoning"):
                        prev[field] = max(prev[field], item[field])
                    if item["credits"] is not None:
                        prev["credits"] = max(float(prev["credits"] or 0), float(item["credits"] or 0))
                    prev["ts"] = min(prev["ts"], item["ts"]) if prev["ts"] else item["ts"]
                    prev["model"] = prev["model"] or item["model"]
                    prev["project"] = prev["project"] or item["project"]

                info = sessions.setdefault(sid, {"path": str(path)})
                info["events"] = info.get("events", 0) + (1 if prev is None else 0)
                info["first_ts"] = min(info["first_ts"], ts) if info.get("first_ts") else ts
                info["last_ts"] = max(info["last_ts"], ts) if info.get("last_ts") else ts
                info["project"] = info.get("project") or short_project(rec.get("cwd"))
                info["model"] = info.get("model") or model
        return file_events


class QoderCnAdapter(QoderAdapter):
    name = "qoder-cn"
    source = "qoder-cn"
    edition = "Qoder CN"
    default_provider_label = "Qoder CN"
