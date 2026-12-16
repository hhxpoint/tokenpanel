"""Agent 资产盘点：客户端总览、Skills、MCP、插件、提示词、会话正文。

全部只读本地配置与技能目录，不修改任何客户端文件；
MCP 的环境变量 / 请求头只返回「键名」，值一律不返回，避免泄露密钥。
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from . import config, db, discovery, registry

SKIP_DIRS = {
    "node_modules", "__pycache__", ".git", ".venv", "venv", "cache", "Cache",
    "logs", "log", "backups", "backup", "file-history", "session-env", "shell-snapshots",
    "todos", "projects", "sessions", "history", "statsig", "store",
}
MAX_WALK_FILES = 4000
SENSITIVE_WORDS = ("token", "key", "secret", "password", "passwd", "auth", "cookie", "credential")
SECRET_ARG_RE = re.compile(r"(?i)((?:token|key|secret|password|auth|apikey|api_key)[^=\s]*=)(\S+)")


def _home() -> Path:
    return config.HOME


# ------------------------------------------------------------------ 通用工具

def _read_text(path: Path, limit: int = 400_000) -> str:
    try:
        if path.stat().st_size > limit * 4:
            return ""
        return path.read_text(encoding="utf-8-sig", errors="replace")[:limit]
    except OSError:
        return ""


def _load_json(path: Path):
    try:
        raw = path.read_text(encoding="utf-8-sig", errors="replace")
        # 容忍 // 注释（部分客户端用 jsonc）
        if raw.lstrip().startswith("//") or "//" in raw[:200]:
            raw = re.sub(r"(?m)^\s*//.*$", "", raw)
        return json.loads(raw)
    except (OSError, json.JSONDecodeError, TypeError, ValueError):
        return None


def _parse_frontmatter(text: str) -> tuple[dict, str]:
    """解析 Markdown 开头的 YAML frontmatter，返回 (字段, 正文)。"""
    meta: dict[str, str] = {}
    body = text
    if text.startswith("\ufeff"):
        text = text[1:]
    if not text.lstrip().startswith("---"):
        return meta, body
    lines = text.splitlines()
    start = next((i for i, ln in enumerate(lines) if ln.strip() == "---"), None)
    if start is None:
        return meta, body
    end = next((i for i in range(start + 1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        return meta, body
    key = None
    buf: list[str] = []
    for ln in lines[start + 1 : end]:
        m = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", ln)
        if m and not ln.startswith((" ", "\t")):
            if key is not None:
                meta[key] = " ".join(x.strip() for x in buf).strip()
            key = m.group(1).strip()
            val = m.group(2).strip()
            buf = [] if val in ("", ">", "|", ">-", "|-") else [val.strip("'\"")]
        elif key is not None:
            buf.append(ln)
    if key is not None:
        meta[key] = " ".join(x.strip() for x in buf).strip()
    body = "\n".join(lines[end + 1 :]).lstrip("\n")
    return meta, body


def _first_paragraph(body: str) -> str:
    for para in re.split(r"\n\s*\n", body):
        text = " ".join(para.split())
        if text and not text.startswith(("#", "```", "---", "|", "<!--")):
            return text[:240]
    return ""


def _iso_summary(meta: dict, body: str) -> tuple[str | None, str]:
    name = meta.get("name") or meta.get("title")
    desc = meta.get("description") or meta.get("summary") or _first_paragraph(body)
    if isinstance(desc, str):
        desc = desc.strip()
    return (str(name).strip() if name else None), str(desc or "")[:400]


def _walk_files(root: Path, names: set[str], max_depth: int = 4) -> list[Path]:
    """在 root 下找文件名属于 names 的文件（限制深度和数量）。"""
    found: list[Path] = []
    root = Path(root)
    if not root.is_dir():
        return found
    base_depth = len(root.parts)
    for dirpath, dirnames, files in os.walk(root, onerror=lambda _e: None):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")][:40]
        if len(Path(dirpath).parts) - base_depth > max_depth:
            dirnames[:] = []
            continue
        for f in files:
            if f.lower() in names:
                found.append(Path(dirpath) / f)
                if len(found) >= MAX_WALK_FILES:
                    return found
    return found


# ------------------------------------------------------------------ Skills

def skill_roots() -> list[tuple[str, Path]]:
    h = _home()
    roots: list[tuple[str, Path]] = [
        ("claude", h / ".claude" / "skills"),
        ("qoder-cn", config.CONFIG_ROOTS["qoder-cn"] / "skills"),
        ("qoder", config.CONFIG_ROOTS["qoder"] / "skills"),
        ("dsh", h / ".dsh" / "skills"),
        ("workbuddy", h / ".workbuddy" / "skills"),
        ("codex", h / ".codex" / "skills"),
        ("codebuddy", config.CONFIG_ROOTS["codebuddy"] / "skills"),
        ("copilot", h / ".copilot" / "skills"),
        ("opencode", h / ".config" / "opencode" / "skills"),
        ("opencode", h / ".opencode" / "skills"),
        ("gemini", h / ".gemini" / "skills"),
        ("kimi", config.CONFIG_ROOTS["kimi"] / "skills"),
        ("zcode", h / ".zcode" / "cli" / "skills"),
        ("agents", h / ".agents" / "skills"),
    ]
    seen: set[tuple[str, str]] = set()
    out: list[tuple[str, Path]] = []
    for client, path in roots:
        key = (client, str(path))
        if key in seen:
            continue
        seen.add(key)
        try:
            if path.is_dir():
                out.append((client, path))
        except OSError:
            continue
    return out


def scan_skills() -> dict:
    items: dict[str, dict] = {}
    errors: list[str] = []
    for client, root in skill_roots():
        try:
            files = list(_walk_files(root, {"skill.md"}, max_depth=3))
        except Exception as exc:
            errors.append(f"{client}: {exc}")
            continue
        for path in files:
            try:
                text = _read_text(path, 200_000)
                meta, body = _parse_frontmatter(text)
                fm_name, desc = _iso_summary(meta, body)
                name = fm_name or path.parent.name
                key = name.strip().lower()
                if not key:
                    continue
                item = items.setdefault(
                    key,
                    {
                        "id": key,
                        "name": name,
                        "description": desc,
                        "version": "",
                        "clients": [],
                        "installs": [],
                        "modified": 0,
                        "size": 0,
                    },
                )
                if not item["description"] and desc:
                    item["description"] = desc
                if meta.get("version") and not item.get("version"):
                    item["version"] = str(meta["version"])
                st = path.stat()
                install = {
                    "client": client,
                    "client_label": registry.label_of(client),
                    "color": registry.color_of(client),
                    "path": str(path),
                    "dir": str(path.parent),
                    "description": desc,
                    "allowed_tools": str(meta.get("allowed-tools") or meta.get("allowed_tools") or ""),
                    "license": str(meta.get("license") or ""),
                    "modified": int(st.st_mtime),
                    "size": int(st.st_size),
                }
                item["installs"].append(install)
                if client not in item["clients"]:
                    item["clients"].append(client)
                item["modified"] = max(item["modified"], int(st.st_mtime))
                item["size"] += int(st.st_size)
            except Exception as exc:
                errors.append(f"{client}/{path.parent.name}: {exc}")
    out = sorted(items.values(), key=lambda x: (-len(x["clients"]), x["name"].lower()))
    by_client: dict[str, int] = {}
    for it in out:
        for c in it["clients"]:
            by_client[c] = by_client.get(c, 0) + 1
    return {
        "items": out,
        "count": len(out),
        "installs": sum(len(x["installs"]) for x in out),
        "by_client": by_client,
        "errors": errors[:10],
        "roots": [{"client": c, "path": str(p)} for c, p in skill_roots()],
    }


def skill_content(path: str) -> dict | None:
    """只允许读取扫描结果里出现过的 SKILL.md。"""
    target = Path(path)
    for _client, root in skill_roots():
        try:
            target.resolve().relative_to(root.resolve())
        except (ValueError, OSError):
            continue
        if target.is_file() and target.name.lower() == "skill.md":
            text = _read_text(target, 120_000)
            meta, body = _parse_frontmatter(text)
            name, desc = _iso_summary(meta, body)
            return {
                "name": name or target.parent.name,
                "description": desc,
                "path": str(target),
                "content": text[:120_000],
                "truncated": len(text) > 120_000,
                "meta": meta,
            }
        return None
    return None


# ------------------------------------------------------------------ MCP

def _mask_env(env) -> list[str]:
    if isinstance(env, dict):
        return sorted(str(k) for k in env)
    return []


def _mask_url(url: str | None) -> str | None:
    if not url or not isinstance(url, str):
        return None
    try:
        parts = urlsplit(url)
        netloc = parts.netloc
        if "@" in netloc:
            host = netloc.rsplit("@", 1)[1]
            netloc = "***@" + host  # 去掉 URL 里可能携带的账号或密钥
        if not parts.query:
            return urlunsplit((parts.scheme, netloc, parts.path, "", parts.fragment))
        q = []
        for k, v in parse_qsl(parts.query, keep_blank_values=True):
            if any(w in k.lower() for w in SENSITIVE_WORDS):
                v = "***"
            q.append((k, v))
        return urlunsplit((
            parts.scheme, netloc, parts.path,
            urlencode(q).replace("%2A%2A%2A", "***"), parts.fragment,
        ))
    except ValueError:
        return url


def _mask_args(args) -> list[str]:
    if isinstance(args, str):
        args = [args]
    if not isinstance(args, list):
        return []
    out: list[str] = []
    for a in args[:40]:
        s = str(a)
        s = SECRET_ARG_RE.sub(r"\1***", s)
        if len(s) > 200:
            s = s[:200] + "…"
        out.append(s)
    return out


def _normalize_mcp_entry(name: str, cfg, client: str, source_path: str) -> dict | None:
    if not isinstance(cfg, dict):
        return None
    transport = str(cfg.get("type") or cfg.get("transport") or "").lower()
    command = cfg.get("command")
    args = cfg.get("args")
    url = cfg.get("url") or cfg.get("httpUrl") or cfg.get("serverUrl") or cfg.get("endpoint")
    if isinstance(command, list):  # opencode 风格 command: ["npx", ...]
        cmd_list = [str(x) for x in command]
        command = cmd_list[0] if cmd_list else None
        args = cmd_list[1:]
    if not transport:
        transport = "http" if url else ("stdio" if command else "unknown")
    enabled = cfg.get("enabled")
    if enabled is None:
        enabled = not bool(cfg.get("disabled"))
    raw_headers = cfg.get("headers")
    headers: dict = raw_headers if isinstance(raw_headers, dict) else {}
    return {
        "name": name,
        "client": client,
        "client_label": registry.label_of(client),
        "color": registry.color_of(client),
        "transport": transport,
        "command": str(command) if command else None,
        "args": _mask_args(args),
        "url": _mask_url(str(url) if url else None),
        "env_keys": _mask_env(cfg.get("env") or cfg.get("environment")),
        "header_keys": sorted(str(k) for k in headers),
        "enabled": bool(enabled),
        "source": source_path,
    }


def _mcp_from_json(path: Path, client: str, key: str = "mcpServers") -> list[dict]:
    data = _load_json(path)
    if not isinstance(data, dict):
        return []
    servers = data.get(key)
    if not isinstance(servers, dict):
        return []
    out = []
    for name, cfg in servers.items():
        entry = _normalize_mcp_entry(str(name), cfg, client, str(path))
        if entry:
            out.append(entry)
    return out


def _parse_codex_mcp(path: Path) -> list[dict]:
    """轻量解析 config.toml 的 [mcp_servers.<name>] 段（仅取白名单字段）。"""
    text = _read_text(path, 200_000)
    if not text:
        return []
    sections: dict[str, dict] = {}
    current = None
    for line in text.splitlines():
        s = line.strip()
        m = re.match(r'^\[mcp_servers\.(?:"([^"]+)"|([^.\]]+))\]', s)
        if m:
            current = m.group(1) or m.group(2)
            sections.setdefault(current, {})
            continue
        if s.startswith("["):
            current = None
            continue
        if current is None or "=" not in s or s.startswith("#"):
            continue
        k, v = s.split("=", 1)
        k = k.strip()
        v = v.strip()
        if k not in ("command", "args", "url", "env", "enabled", "disabled"):
            continue
        if v.startswith("[") and v.endswith("]"):
            items = re.findall(r'"((?:[^"\\]|\\.)*)"|\'([^\']*)\'', v)
            sections[current][k] = [a or b for a, b in items]
        elif v.startswith("{") and v.endswith("}"):
            if k == "env":
                keys = re.findall(r'([A-Za-z_][A-Za-z0-9_]*)\s*=', v)
                sections[current]["env"] = dict.fromkeys(keys, "")
        else:
            if v.lower() in ("true", "false"):
                sections[current][k] = v.lower() == "true"
            else:
                sections[current][k] = v.strip().strip('"').strip("'")
    out = []
    for name, cfg in sections.items():
        entry = _normalize_mcp_entry(name, cfg, "codex", str(path))
        if entry:
            out.append(entry)
    return out


def _mcp_from_ccswitch(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    out: list[dict] = []
    try:
        conn = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True, timeout=2)
        conn.row_factory = sqlite3.Row
        try:
            rows = conn.execute("SELECT id, name, server_config, description FROM mcp_servers").fetchall()
        finally:
            conn.close()
    except sqlite3.Error:
        return []
    for r in rows:
        try:
            cfg = json.loads(r["server_config"])
        except (json.JSONDecodeError, TypeError):
            cfg = {}
        entry = _normalize_mcp_entry(str(r["name"] or r["id"]), cfg, "ccswitch", str(path))
        if entry:
            if r["description"]:
                entry["description"] = str(r["description"])[:200]
            out.append(entry)
    return out


def scan_mcp() -> dict:
    h = _home()
    sources: list[tuple[str, Path, str]] = [
        ("claude", h / ".claude.json", "json"),
        ("claude", h / ".claude" / "settings.json", "json"),
        ("qoder-cn", config.CONFIG_ROOTS["qoder-cn"] / "settings.json", "json"),
        ("qoder-cn", config.CONFIG_ROOTS["qoder-cn"] / "mcp.json", "json"),
        ("qoder", config.CONFIG_ROOTS["qoder"] / "settings.json", "json"),
        ("qoder", config.CONFIG_ROOTS["qoder"] / "mcp.json", "json"),
        ("workbuddy", h / ".workbuddy" / "mcp.json", "json"),
        ("workbuddy", h / ".workbuddy" / ".mcp.json", "json"),
        ("codebuddy", config.CONFIG_ROOTS["codebuddy"] / "mcp.json", "json"),
        ("codex", h / ".codex" / "config.toml", "codex"),
        ("gemini", h / ".gemini" / "settings.json", "json"),
        ("copilot", h / ".copilot" / "mcp-config.json", "json"),
        ("opencode", h / ".config" / "opencode" / "opencode.json", "opencode"),
        ("opencode", h / ".config" / "opencode" / "opencode.jsonc", "opencode"),
        ("kimi", config.CONFIG_ROOTS["kimi"] / "mcp.json", "json"),
        ("kimi", config.CONFIG_ROOTS["kimi"] / "settings.json", "json"),
        ("zcode", h / ".zcode" / "cli" / "config.json", "json"),
        ("ccswitch", config.SOURCES.get("ccswitch", Path("")) if isinstance(config.SOURCES.get("ccswitch"), Path) else Path(""), "ccswitch"),
    ]
    entries: list[dict] = []
    checked: list[dict] = []
    for client, path, kind in sources:
        if not isinstance(path, Path):
            continue
        exists = path.is_file()
        checked.append({"client": client, "path": str(path), "exists": exists, "kind": kind})
        if not exists:
            continue
        try:
            if kind == "json":
                entries.extend(_mcp_from_json(path, client))
            elif kind == "codex":
                entries.extend(_parse_codex_mcp(path))
            elif kind == "opencode":
                entries.extend(_mcp_from_json(path, client, key="mcp"))
            elif kind == "ccswitch":
                entries.extend(_mcp_from_ccswitch(path))
        except Exception:
            continue

    # 按服务名聚合
    merged: dict[str, dict] = {}
    for e in entries:
        key = e["name"].strip().lower()
        if not key:
            continue
        item = merged.setdefault(
            key,
            {
                "id": key,
                "name": e["name"],
                "clients": [],
                "transports": [],
                "entries": [],
                "description": "",
            },
        )
        if e["client"] not in item["clients"]:
            item["clients"].append(e["client"])
        if e["transport"] not in item["transports"]:
            item["transports"].append(e["transport"])
        item["entries"].append(e)
        if e.get("description") and not item["description"]:
            item["description"] = e["description"]
    # 同一 (客户端, 配置源) 的重复（如同时读到 settings.json 与 mcp.json）只保留一份
    for item in merged.values():
        uniq: dict[tuple[str, str], dict] = {}
        for e in item["entries"]:
            uniq.setdefault((e["client"], e["name"]), e)
        item["entries"] = list(uniq.values())
        item["clients"] = sorted({e["client"] for e in item["entries"]},
                                 key=lambda c: list(registry.CLIENTS).index(c) if c in registry.CLIENTS else 99)
    items = sorted(merged.values(), key=lambda x: (-len(x["clients"]), x["name"].lower()))
    return {
        "items": items,
        "count": len(items),
        "by_client": {c: sum(1 for it in items if c in it["clients"]) for c in {c for it in items for c in it["clients"]}},
        "checked": checked,
    }


# ------------------------------------------------------------------ 插件

def _parse_codex_plugins(path: Path) -> list[dict]:
    text = _read_text(path, 200_000)
    out = []
    for m in re.finditer(r'\[plugins\."([^"]+)"\]\s*enabled\s*=\s*(true|false)', text):
        out.append({"id": m.group(1), "name": m.group(1), "enabled": m.group(2) == "true",
                    "version": "", "marketplace": "", "install_path": "", "source": str(path)})
    return out


def scan_plugins() -> dict:
    h = _home()
    items: dict[str, dict] = {}

    def add(client: str, pid: str, *, name: str = "", enabled: bool | None = True,
            version: str = "", marketplace: str = "", install_path: str = "", source: str = "") -> None:
        key = pid.strip().lower()
        if not key:
            return
        item = items.setdefault(key, {"id": pid, "name": name or pid, "version": version or "",
                                      "marketplace": marketplace or "", "installs": []})
        if not item.get("name") or item["name"] == item["id"]:
            item["name"] = name or pid
        if version and not item.get("version"):
            item["version"] = version
        if marketplace and not item.get("marketplace"):
            item["marketplace"] = marketplace
        item["installs"].append({
            "client": client, "client_label": registry.label_of(client), "color": registry.color_of(client),
            "enabled": enabled, "version": version, "install_path": install_path, "source": source,
        })

    # Qoder CN / Qoder：settings.json enabledPlugins + installed_plugins*.json
    for client in ("qoder-cn", "qoder"):
        cfg = config.CONFIG_ROOTS[client]
        settings = _load_json(cfg / "settings.json")
        enabled_map = settings.get("enabledPlugins") if isinstance(settings, dict) else None
        if isinstance(enabled_map, dict):
            for pid, enabled in enabled_map.items():
                add(client, str(pid), enabled=bool(enabled), source=str(cfg / "settings.json"))
        for fname in ("installed_plugins_v2.json", "installed_plugins.json"):
            data = _load_json(cfg / "plugins" / fname)
            if not isinstance(data, dict):
                continue
            plugins = data.get("plugins")
            if isinstance(plugins, dict):
                for pid, arr in plugins.items():
                    first = arr[0] if isinstance(arr, list) and arr else (arr if isinstance(arr, dict) else {})
                    if not isinstance(first, dict):
                        continue
                    add(client, str(pid), name=str(first.get("displayName") or pid),
                        version=str(first.get("version") or ""), install_path=str(first.get("installPath") or ""),
                        source=str(cfg / "plugins" / fname))
            elif isinstance(plugins, list):
                for p in plugins:
                    if isinstance(p, dict):
                        add(client, str(p.get("id") or p.get("name") or ""), name=str(p.get("displayName") or p.get("name") or ""),
                            version=str(p.get("version") or ""), install_path=str(p.get("installPath") or ""),
                            source=str(cfg / "plugins" / fname))

    # Claude：settings.json enabledPlugins + ~/.claude/plugins/store/*.json
    claude_settings = _load_json(h / ".claude" / "settings.json")
    if isinstance(claude_settings, dict) and isinstance(claude_settings.get("enabledPlugins"), dict):
        for pid, enabled in claude_settings["enabledPlugins"].items():
            add("claude", str(pid), enabled=bool(enabled), source=str(h / ".claude" / "settings.json"))
    store = h / ".claude" / "plugins" / "store"
    if store.is_dir():
        try:
            for f in list(store.glob("*.json"))[:200]:
                data = _load_json(f)
                if isinstance(data, dict):
                    pid = str(data.get("id") or data.get("name") or f.stem)
                    add("claude", pid, name=str(data.get("name") or pid), version=str(data.get("version") or ""),
                        install_path=str(f.with_suffix("")), source=str(f))
        except OSError:
            pass

    # ZCode：installed_plugins.json
    zpath = h / ".zcode" / "cli" / "plugins" / "installed_plugins.json"
    zdata = _load_json(zpath)
    if isinstance(zdata, dict) and isinstance(zdata.get("plugins"), list):
        for p in zdata["plugins"]:
            if isinstance(p, dict):
                add("zcode", str(p.get("id") or p.get("name") or ""), name=str(p.get("name") or p.get("id") or ""),
                    version=str(p.get("version") or ""), marketplace=str(p.get("marketplace") or ""),
                    install_path=str(p.get("installPath") or ""), source=str(zpath))

    # Codex：config.toml [plugins."x@y"]
    for p in _parse_codex_plugins(h / ".codex" / "config.toml"):
        add("codex", p["id"], enabled=p["enabled"], source=p["source"])

    out = []
    for item in items.values():
        clients = []
        for inst in item["installs"]:
            if inst["client"] not in clients:
                clients.append(inst["client"])
        out.append({
            "id": item["id"],
            "name": item["name"] or item["id"],
            "version": item.get("version", ""),
            "marketplace": item.get("marketplace", ""),
            "clients": clients,
            "enabled": any(bool(i.get("enabled")) for i in item["installs"]),
            "installs": item["installs"],
        })
    out.sort(key=lambda x: (-len(x["clients"]), x["name"].lower()))
    return {
        "items": out,
        "count": len(out),
        "by_client": {c: sum(1 for it in out if c in it["clients"]) for c in {c for it in out for c in it["clients"]}},
    }


# ------------------------------------------------------------------ 提示词 / 命令

def prompt_roots() -> list[tuple[str, Path]]:
    h = _home()
    roots = [
        ("claude", h / ".claude" / "commands"),
        ("claude", h / ".claude" / "prompts"),
        ("codex", h / ".codex" / "prompts"),
        ("qoder-cn", config.CONFIG_ROOTS["qoder-cn"] / "commands"),
        ("qoder", config.CONFIG_ROOTS["qoder"] / "commands"),
        ("dsh", h / ".dsh" / "commands"),
        ("workbuddy", h / ".workbuddy" / "commands"),
        ("kimi", config.CONFIG_ROOTS["kimi"] / "commands"),
        ("gemini", h / ".gemini" / "commands"),
        ("zcode", h / ".zcode" / "cli" / "commands"),
    ]
    return [(c, p) for c, p in roots if p.is_dir()]


def scan_prompts() -> dict:
    items: list[dict] = []
    for client, root in prompt_roots():
        files: list[Path] = []
        for dirpath, dirnames, names in os.walk(root, onerror=lambda _e: None):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")][:30]
            if len(Path(dirpath).relative_to(root).parts) > 4:
                dirnames[:] = []
                continue
            for n in names:
                if n.lower().endswith((".md", ".txt", ".toml", ".prompt")):
                    files.append(Path(dirpath) / n)
                    if len(files) >= 500:
                        break
            if len(files) >= 500:
                break
        for path in files:
            try:
                text = _read_text(path, 100_000)
                meta, body = _parse_frontmatter(text)
                desc = meta.get("description") or meta.get("summary") or _first_paragraph(body)
                st = path.stat()
                rel = path.relative_to(root).with_suffix("").as_posix()
                items.append({
                    "id": f"{client}:{rel}",
                    "name": str(meta.get("name") or rel.replace("/", " / ")),
                    "command": "/" + rel.replace("/", ":"),
                    "client": client,
                    "client_label": registry.label_of(client),
                    "color": registry.color_of(client),
                    "description": str(desc or "")[:240],
                    "path": str(path),
                    "size": int(st.st_size),
                    "modified": int(st.st_mtime),
                    "preview": body[:240],
                })
            except OSError:
                continue
    items.sort(key=lambda x: (x["client"], x["name"].lower()))
    return {"items": items, "count": len(items),
            "by_client": {c: sum(1 for it in items if it["client"] == c) for c in {it["client"] for it in items}}}


def prompt_content(path: str) -> dict | None:
    target = Path(path)
    for _client, root in prompt_roots():
        try:
            target.resolve().relative_to(root.resolve())
        except (ValueError, OSError):
            continue
        if target.is_file():
            text = _read_text(target, 120_000)
            meta, body = _parse_frontmatter(text)
            return {"name": target.stem, "path": str(target), "content": text, "meta": meta, "body": body}
        return None
    return None


# ------------------------------------------------------------------ 客户端总览

def agents_overview() -> dict:
    skills = scan_skills()
    mcp = scan_mcp()
    plugins = scan_plugins()
    prompts = scan_prompts()

    with db.session() as conn:
        stats_rows = conn.execute(
            """SELECT client, COUNT(*) AS calls,
                      SUM(input+output+cache_read+cache_write) AS tokens,
                      SUM(cost_usd) AS cost,
                      SUM(COALESCE(credits,0)) AS credits,
                      MIN(ts) AS first_ts, MAX(ts) AS last_ts
               FROM usage_event GROUP BY client"""
        ).fetchall()
        sess_rows = conn.execute(
            "SELECT client, COUNT(DISTINCT session_id) AS sessions FROM usage_event GROUP BY client"
        ).fetchall()
    stats = {r["client"]: dict(r) for r in stats_rows}
    sess = {r["client"]: int(r["sessions"] or 0) for r in sess_rows}

    # 轻量探测：只看已知位置是否存在，避免在客户端总览里做全量目录扫描
    found_by_client: dict[str, dict] = {}
    try:
        for known, path, kind, evidence in discovery.known_paths():
            try:
                exists = path.exists()
            except OSError:
                exists = False
            if exists:
                found_by_client.setdefault(
                    registry.canonical(known),
                    {"path": str(path), "kind": kind, "evidence": evidence},
                )
    except Exception:
        pass

    skill_counts = skills.get("by_client", {})
    mcp_counts = mcp.get("by_client", {})
    plugin_counts = plugins.get("by_client", {})
    prompt_counts = prompts.get("by_client", {})

    # 适配器是否可用（数据源存在）
    from . import ingest as _ingest  # 延迟导入避免循环

    adapter_status: dict[str, dict] = {}
    for adapter in _ingest.build(include_generic=False):
        try:
            adapter_status[adapter.name] = {
                "available": bool(adapter.available()),
                "root": str(getattr(adapter, "projects", adapter.root)),
            }
        except Exception:
            adapter_status[adapter.name] = {"available": False, "root": ""}

    clients: list[dict] = []
    for cid, meta in registry.CLIENTS.items():
        if cid == "ccswitch":
            continue
        st = stats.get(cid)
        found = found_by_client.get(cid)
        source_keys = {
            "qoder-cn": ["qoder-cn"], "qoder": ["qoder"],
            "workbuddy": ["workbuddy", "workbuddy-projects"],
            "codebuddy": ["codebuddy"], "codebuddy-ide": ["codebuddy-ide"],
        }.get(cid, [cid])
        available = any(adapter_status.get(k, {}).get("available") for k in source_keys)
        installed = bool(available or found)
        caps = set(meta.get("capabilities", []))
        if st and st.get("calls"):
            status = "active"
        elif installed and caps:
            # 装了但还没采到用量（可能尚无调用或缺少依赖）
            status = "idle" if "usage" in caps else "detected"
        elif installed:
            status = "detected"
        else:
            status = "absent"
        clients.append({
            "id": cid,
            "label": meta["label"],
            "short": meta.get("short", meta["label"]),
            "vendor": meta.get("vendor", ""),
            "color": meta.get("color", "#888"),
            "note": meta.get("note", ""),
            "capabilities": sorted(caps),
            "installed": installed,
            "status": status,
            "path": (found or {}).get("path") or next(
                (adapter_status.get(k, {}).get("root") for k in source_keys if adapter_status.get(k, {}).get("available")),
                "",
            ),
            "usage": {
                "calls": int(st["calls"]) if st else 0,
                "tokens": int(st["tokens"] or 0) if st else 0,
                "cost": round(float(st["cost"] or 0), 4) if st else 0.0,
                "credits": round(float(st["credits"] or 0), 2) if st else 0.0,
                "first_ts": st["first_ts"] if st else None,
                "last_ts": st["last_ts"] if st else None,
            },
            "counts": {
                "sessions": sess.get(cid, 0),
                "skills": int(skill_counts.get(cid, 0)),
                "mcp": int(mcp_counts.get(cid, 0)),
                "plugins": int(plugin_counts.get(cid, 0)),
                "prompts": int(prompt_counts.get(cid, 0)),
            },
        })

    active = [c for c in clients if c["status"] == "active"]
    installed_list = [c for c in clients if c["installed"]]
    return {
        "clients": clients,
        "summary": {
            "clients_total": len(clients),
            "clients_installed": len(installed_list),
            "clients_active": len(active),
            "calls": sum(c["usage"]["calls"] for c in clients),
            "tokens": sum(c["usage"]["tokens"] for c in clients),
            "cost": round(sum(c["usage"]["cost"] for c in clients), 4),
            "credits": round(sum(c["usage"]["credits"] for c in clients), 2),
            "skills": skills.get("count", 0),
            "mcp": mcp.get("count", 0),
            "plugins": plugins.get("count", 0),
            "prompts": prompts.get("count", 0),
        },
        "sources": adapter_status,
        "checked": [
            {"client": c, "path": str(p), "exists": bool(p.exists())}
            for c, p, _k, _e in discovery.known_paths()
        ],
    }


# ------------------------------------------------------------------ 会话正文

def _find_session_file(client: str, session_id: str) -> Path | None:
    roots: list[Path] = []
    if client in ("claude", "codex", "dsh"):
        roots = [config.SOURCES.get(client, Path(""))]
    elif client in ("qoder-cn", "qoder"):
        cfg = config.CONFIG_ROOTS.get(client)
        if cfg:
            roots = [cfg / "projects"]
    elif client == "workbuddy":
        roots = [config.SOURCES.get("workbuddy-projects", Path(""))]
    elif client == "codebuddy":
        cfg = config.CONFIG_ROOTS.get("codebuddy")
        if cfg:
            roots = [cfg / "projects"]
    elif client == "kimi":
        cfg = config.CONFIG_ROOTS.get("kimi")
        if cfg:
            roots = [cfg / "sessions"]
    safe = session_id.replace("/", "").replace("\\", "").replace("..", "")
    if not safe:
        return None
    for root in roots:
        root = Path(root)
        if not root.is_dir():
            continue
        for dirpath, dirnames, names in os.walk(root, onerror=lambda _e: None):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS][:30]
            if os.path.basename(dirpath) == safe:
                for n in names:
                    if n.endswith((".jsonl", ".zst", ".zstd", ".gz")):
                        return Path(dirpath) / n
            for n in names:
                stem = n.split(".")[0]
                if stem == safe and n.endswith((".jsonl", ".zst", ".zstd", ".gz")):
                    return Path(dirpath) / n
    return None


def _open_lines(path: Path):
    suffix = path.suffix.lower()
    if suffix in (".zst", ".zstd"):
        try:
            import io

            import zstandard as zstd

            raw = path.read_bytes()
            with zstd.ZstdDecompressor().stream_reader(io.BytesIO(raw)) as reader:
                yield from io.TextIOWrapper(reader, encoding="utf-8", errors="replace")
        except Exception:
            return
        return
    if suffix == ".gz":
        import gzip

        with gzip.open(path, "rt", encoding="utf-8", errors="replace") as fh:
            yield from fh
        return
    with path.open("r", encoding="utf-8", errors="replace") as fh:
        yield from fh


def _blocks_to_parts(content) -> tuple[str, list[str]]:
    texts: list[str] = []
    tools: list[str] = []
    if isinstance(content, str):
        s = content.strip()
        if s.startswith("["):
            try:
                parsed = json.loads(s)
                if isinstance(parsed, list):
                    return _blocks_to_parts(parsed)
            except json.JSONDecodeError:
                pass
        return content, tools
    if isinstance(content, list):
        for b in content:
            if isinstance(b, str):
                texts.append(b)
            elif isinstance(b, dict):
                btype = str(b.get("type") or "")
                if btype in ("text", "input_text", "output_text") and b.get("text"):
                    texts.append(str(b["text"]))
                elif btype in ("tool_use", "tool-call", "tool_call"):
                    tools.append(str(b.get("name") or b.get("toolName") or "tool"))
                elif btype == "tool_result" and isinstance(b.get("content"), str):
                    texts.append(b["content"])
    return "\n".join(texts), tools


def session_transcript(client: str, session_id: str, limit: int = 240) -> dict:
    """按需解析会话原文（截断每条消息，控制响应体积）。"""
    limit = max(1, min(int(limit or 240), 600))
    path = _find_session_file(client, session_id)
    if path is None or not path.exists():
        try:
            with db.session() as conn:
                row = conn.execute(
                    "SELECT path FROM session_meta WHERE client=? AND session_id=?",
                    (client, session_id),
                ).fetchone()
            if row and row["path"]:
                path = Path(row["path"])
        except Exception:
            pass
    if path is None or not path.exists():
        return {"messages": [], "path": None, "error": "未找到会话原文文件"}
    if path.stat().st_size > 80 * 1024 * 1024:
        return {"messages": [], "path": str(path), "error": "会话文件过大，已跳过正文解析"}

    messages: list[dict] = []
    try:
        for line in _open_lines(path):
            if '"message"' not in line and '"role"' not in line and '"providerData"' not in line and '"type":"user"' not in line and '"type": "user"' not in line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(rec, dict):
                continue
            rtype = rec.get("type")
            ts_raw = rec.get("timestamp") or rec.get("time")
            if isinstance(ts_raw, str) and ts_raw.isdigit():
                ts_raw = int(ts_raw)
            ts = ts_raw if isinstance(ts_raw, (int, float)) else None
            if isinstance(ts_raw, str):
                from .adapters.base import parse_iso_ms

                ts = parse_iso_ms(ts_raw)
            # 形态 A：Claude / Qoder / Codex 风格
            msg = rec.get("message")
            if isinstance(msg, dict):
                role = msg.get("role") or (rtype if rtype in ("user", "assistant", "system") else None)
                if role not in ("user", "assistant", "system"):
                    role = None
                if role:
                    text, tools = _blocks_to_parts(msg.get("content"))
                    if not text and not tools:
                        continue
                    raw_usage = msg.get("usage")
                    usage: dict = raw_usage if isinstance(raw_usage, dict) else {}
                    messages.append({
                        "role": role,
                        "ts": int(ts) if ts else None,
                        "text": text[:4000],
                        "truncated": len(text) > 4000,
                        "tools": tools[:20],
                        "model": msg.get("model"),
                        "tokens": (int(usage.get("input_tokens") or 0) + int(usage.get("output_tokens") or 0)) or None,
                    })
                    continue
            # 形态 B：WorkBuddy / CodeBuddy 风格
            if rtype == "message" and rec.get("role") in ("user", "assistant"):
                text, tools = _blocks_to_parts(rec.get("content"))
                # 去掉用户消息里的系统注入上下文
                cut = text.find("<system-reminder")
                if cut >= 0 and rec.get("role") == "user":
                    text = text[:cut].strip()
                if not text and not tools:
                    continue
                messages.append({
                    "role": rec.get("role"),
                    "ts": int(ts) if ts else None,
                    "text": text[:4000],
                    "truncated": len(text) > 4000,
                    "tools": tools[:20],
                    "model": (rec.get("providerData") or {}).get("model") if isinstance(rec.get("providerData"), dict) else None,
                    "tokens": None,
                })
                continue
            if rtype == "function_call" and rec.get("name"):
                args = rec.get("arguments")
                messages.append({
                    "role": "tool",
                    "ts": int(ts) if ts else None,
                    "text": str(args)[:1200] if args else "",
                    "truncated": False,
                    "tools": [str(rec.get("name"))],
                    "model": None,
                    "tokens": None,
                })
                continue
            if rtype == "reasoning" and isinstance(rec.get("content"), str) and rec["content"] not in ("[]", ""):
                messages.append({
                    "role": "thinking",
                    "ts": int(ts) if ts else None,
                    "text": rec["content"][:1500],
                    "truncated": len(rec["content"]) > 1500,
                    "tools": [],
                    "model": None,
                    "tokens": None,
                })
                continue
    except OSError as exc:
        return {"messages": messages[-limit:], "path": str(path), "error": str(exc)}

    # 过滤空文本 + 只保留最近 limit 条
    messages = [m for m in messages if (m.get("text") or m.get("tools"))]
    total = len(messages)
    return {"messages": messages[-limit:], "path": str(path), "total": total, "truncated": total > limit}
