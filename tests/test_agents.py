"""Agent 资产盘点：Skills / MCP / 插件 / 提示词 / 客户端总览。"""

from __future__ import annotations

import json

from tokenpanel import agents, config, db
from tokenpanel.adapters.base import Adapter


def _setup_home(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setattr(config, "HOME", home)
    roots = {
        "claude": home / ".claude",
        "codex": home / ".codex",
        "dsh": home / ".dsh",
        "opencode": home / ".config" / "opencode",
        "workbuddy": home / ".workbuddy",
        "qoder-cn": home / ".qoder-cn",
        "qoder": home / ".qoder",
        "zcode": home / ".zcode" / "cli",
        "codebuddy": home / ".codebuddy",
        "codebuddy-ide": home / ".codebuddy-ide",
        "copilot": home / ".copilot",
        "gemini": home / ".gemini",
        "kimi": home / ".kimi-code",
    }
    monkeypatch.setattr(config, "CONFIG_ROOTS", roots)
    monkeypatch.setattr(config, "SOURCES", {**config.SOURCES, "ccswitch": tmp_path / "missing.db"})
    return home, roots


def test_skills_scan_dedupe_and_content(tmp_path, monkeypatch):
    home, _roots = _setup_home(tmp_path, monkeypatch)
    a = home / ".claude" / "skills" / "alpha"
    a.mkdir(parents=True)
    (a / "SKILL.md").write_text(
        "---\nname: Alpha Skill\ndescription: 第一个技能\nversion: 1.2.0\n---\n# Alpha\n正文",
        encoding="utf-8",
    )
    b = home / ".qoder-cn" / "skills" / "alpha"
    b.mkdir(parents=True)
    (b / "SKILL.md").write_text("---\nname: Alpha Skill\ndescription: 另一个描述\n---\n正文", encoding="utf-8")
    c = home / ".dsh" / "skills" / "group" / "beta"
    c.mkdir(parents=True)
    (c / "SKILL.md").write_text("# Beta\n\n这是没有 frontmatter 的技能。\n", encoding="utf-8")

    data = agents.scan_skills()
    assert data["count"] == 2
    assert data["installs"] == 3
    items = {it["id"]: it for it in data["items"]}
    alpha = items["alpha skill"]
    assert sorted(alpha["clients"]) == ["claude", "qoder-cn"]
    assert alpha["description"] == "第一个技能"
    assert alpha["version"] == "1.2.0"
    assert len(alpha["installs"]) == 2
    beta = items["beta"]
    assert beta["description"].startswith("这是没有")
    assert data["by_client"]["dsh"] == 1

    got = agents.skill_content(str(a / "SKILL.md"))
    assert got and got["name"] == "Alpha Skill" and "正文" in got["content"]
    outside = tmp_path / "SKILL.md"
    outside.write_text("secret", encoding="utf-8")
    assert agents.skill_content(str(outside)) is None, "不在技能目录里的文件不能读取"


def test_mcp_scan_masks_secrets(tmp_path, monkeypatch):
    home, roots = _setup_home(tmp_path, monkeypatch)
    (home / ".claude.json").write_text(json.dumps({
        "mcpServers": {
            "srv": {
                "command": "npx",
                "args": ["-y", "pkg", "--token=SECRET_TOKEN_VALUE"],
                "env": {"API_KEY": "super-secret-value", "DEBUG": "1"},
            }
        }
    }), encoding="utf-8")
    roots["qoder-cn"].mkdir(parents=True)
    (roots["qoder-cn"] / "settings.json").write_text(json.dumps({
        "mcpServers": {
            "srv": {"url": "https://user:pass@example.com/mcp?token=SECRET123&x=1"},
            "remote": {"url": "https://mcp.example.com/sse", "type": "sse",
                       "headers": {"Authorization": "Bearer SECRET_HEADER"}},
        }
    }), encoding="utf-8")
    (home / ".codex").mkdir(parents=True)
    (home / ".codex" / "config.toml").write_text(
        '[mcp_servers.codex_srv]\ncommand = "uvx"\nargs = ["tool", "--flag"]\nenv = { FOO = "bar" }\n',
        encoding="utf-8",
    )

    data = agents.scan_mcp()
    items = {it["name"]: it for it in data["items"]}
    assert set(items) == {"srv", "remote", "codex_srv"}
    assert sorted(items["srv"]["clients"]) == ["claude", "qoder-cn"]
    blob = json.dumps(data, ensure_ascii=False)
    for secret in ("SECRET_TOKEN_VALUE", "super-secret-value", "SECRET123", "SECRET_HEADER", "user:pass"):
        assert secret not in blob, f"密钥不能出现在 MCP 输出里：{secret}"
    claude_entry = next(e for e in items["srv"]["entries"] if e["client"] == "claude")
    assert claude_entry["env_keys"] == ["API_KEY", "DEBUG"]
    assert claude_entry["args"][-1] == "--token=***"
    qoder_entry = next(e for e in items["srv"]["entries"] if e["client"] == "qoder-cn")
    assert "x=1" in qoder_entry["url"] and "token=***" in qoder_entry["url"]
    remote = items["remote"]["entries"][0]
    assert remote["transport"] == "sse" and remote["header_keys"] == ["Authorization"]
    codex = items["codex_srv"]["entries"][0]
    assert codex["transport"] == "stdio" and codex["command"] == "uvx" and codex["args"] == ["tool", "--flag"]
    assert codex["env_keys"] == ["FOO"]


def test_plugins_and_prompts(tmp_path, monkeypatch):
    home, roots = _setup_home(tmp_path, monkeypatch)
    qcfg = roots["qoder-cn"]
    qcfg.mkdir(parents=True)
    (qcfg / "settings.json").write_text(json.dumps({
        "enabledPlugins": {"office-docx@market": True, "disabled@market": False}
    }), encoding="utf-8")
    (qcfg / "plugins").mkdir()
    (qcfg / "plugins" / "installed_plugins_v2.json").write_text(json.dumps({
        "version": 2,
        "plugins": {"office-docx@market": [{"version": "1.0.0", "installPath": "/x/office", "displayName": "Word"}]},
    }), encoding="utf-8")
    (home / ".zcode" / "cli" / "plugins").mkdir(parents=True)
    (home / ".zcode" / "cli" / "plugins" / "installed_plugins.json").write_text(json.dumps({
        "plugins": [{"id": "github@z", "name": "github", "version": "0.1.4", "marketplace": "z", "installPath": "/x/gh"}]
    }), encoding="utf-8")
    hc = home / ".claude"
    hc.mkdir(exist_ok=True)
    (hc / "settings.json").write_text(json.dumps({"enabledPlugins": {"office-docx@market": True}}), encoding="utf-8")
    (home / ".codex").mkdir(parents=True, exist_ok=True)
    (home / ".codex" / "config.toml").write_text('[plugins."pdf@rt"]\nenabled = true\n', encoding="utf-8")

    plugins = agents.scan_plugins()
    by = {p["id"]: p for p in plugins["items"]}
    assert "office-docx@market" in by and by["office-docx@market"]["version"] == "1.0.0"
    assert sorted(by["office-docx@market"]["clients"]) == ["claude", "qoder-cn"]
    assert by["office-docx@market"]["enabled"] is True
    assert by["disabled@market"]["enabled"] is False
    assert by["github@z"]["clients"] == ["zcode"]
    assert by["pdf@rt"]["clients"] == ["codex"]

    cmds = home / ".claude" / "commands"
    cmds.mkdir(parents=True)
    (cmds / "review.md").write_text("---\ndescription: 代码审查\n---\n请审查这段代码。", encoding="utf-8")
    prompts = agents.scan_prompts()
    assert prompts["count"] == 1
    it = prompts["items"][0]
    assert it["client"] == "claude" and it["name"] == "review" and it["command"] == "/review"
    assert it["description"] == "代码审查"
    got = agents.prompt_content(it["path"])
    assert got and "请审查" in got["content"]
    assert agents.prompt_content(str(home / ".claude" / "settings.json")) is None


def test_agents_overview_status(app_home, tmp_path, monkeypatch):
    _home, _roots = _setup_home(tmp_path, monkeypatch)
    from tokenpanel import ingest

    monkeypatch.setattr(ingest, "build", lambda include_generic=True: [])
    monkeypatch.setattr(agents.discovery, "known_paths", list)
    with db.session() as conn:
        db.upsert_events(conn, [Adapter.event(
            client="claude", session_id="s", event_key="k", ts_ms=1_700_000_000_000,
            project="p", model="m", input_tokens=10, output_tokens=5,
        )])
    out = agents.agents_overview()
    assert out["summary"]["clients_total"] >= 15
    clients = {c["id"]: c for c in out["clients"]}
    assert clients["claude"]["status"] == "active"
    assert clients["claude"]["usage"]["calls"] == 1
    assert clients["trae"]["status"] == "absent"
    assert "ccswitch" not in clients
