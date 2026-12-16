"""新增 API 端点：统计、请求日志、会话、Agent 资产与静态资源。"""

from __future__ import annotations

import json
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from tokenpanel import agents, db, server_fallback
from tokenpanel.adapters.base import Adapter

NOW = int(time.time() * 1000)


@pytest.fixture
def server(app_home):
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server_fallback.Handler)
    httpd.daemon_threads = True
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        httpd.shutdown()
        httpd.server_close()


def _get(url):
    with urllib.request.urlopen(url, timeout=15) as resp:
        return resp.status, resp.read(), resp.headers.get("Content-Type", "")


def _seed():
    with db.session() as conn:
        db.upsert_events(conn, [
            Adapter.event(
                client="claude", session_id="s1", event_key="k1", ts_ms=NOW - 1000,
                project="demo", model="claude-opus-5-5", input_tokens=100, output_tokens=50,
                cache_read=300, provider="Anthropic", latency_ms=3000, first_token_ms=1000,
                source="claude",
            ),
            Adapter.event(
                client="qoder-cn", session_id="q1", event_key="k2", ts_ms=NOW - 2000,
                project="demo", model="dfmodel", credits=3.5, provider="Qoder CN", source="qoder-cn",
            ),
        ])
        conn.execute("UPDATE usage_event SET cost_usd=0.25, cost_src='priced' WHERE event_key='k1'")
        db.upsert_sessions(conn, [Adapter.session("claude", "s1", "测试会话", "demo", "claude-opus-5-5", NOW - 1000, NOW - 1000, "claude")])


def test_static_assets_served(server):
    for path, ctype in (("/app.css", "text/css"), ("/app.js", "javascript"), ("/icon.png", "image/png")):
        code, body, ct = _get(server + path)
        assert code == 200 and ctype in ct and len(body) > 100
    # 路径穿越必须 404
    with pytest.raises(urllib.error.HTTPError) as exc:
        _get(server + "/../tokenpanel/db.py")
    assert exc.value.code == 404


def test_meta_and_stats_endpoints(server):
    _seed()
    code, body, _ = _get(server + "/api/meta")
    meta = json.loads(body)
    assert code == 200 and meta["version"] and len(meta["clients"]) >= 15

    ov = json.loads(_get(server + "/api/overview?days=0")[1])
    assert ov["calls"] == 2 and ov["credits"] == 3.5
    assert ov["qoder"]["calls"] == 1 and ov["success_rate"] == 1.0
    assert ov["by_client"][0]["label"]

    tr = json.loads(_get(server + "/api/trend?days=7")[1])
    assert len(tr["days"]) == 7 and "claude" in tr["series"]

    hm = json.loads(_get(server + "/api/heatmap?days=30")[1])
    assert len(hm["tokens"]) == 30 and hm["credits_total"] == 3.5

    models = json.loads(_get(server + "/api/models?days=0&sort=cost&order=desc")[1])
    assert models[0]["model"] == "claude-opus-5-5"
    assert models[0]["clients"] == ["claude"]

    provs = json.loads(_get(server + "/api/providers?days=0")[1])
    assert {p["provider"] for p in provs} == {"Anthropic", "Qoder CN"}

    reqs = json.loads(_get(server + "/api/requests?days=0&client=claude&sort=cost")[1])
    assert reqs["total"] == 1 and reqs["rows"][0]["speed"] == 25.0
    assert reqs["rows"][0]["label"] == "Claude Code"

    ss = json.loads(_get(server + "/api/sessions?days=0")[1])
    by = {s["client"]: s for s in ss}
    assert by["claude"]["title"] == "测试会话"
    det = json.loads(_get(server + "/api/session?client=claude&id=s1")[1])
    assert det["calls"] == 1 and det["events"][0]["model"] == "claude-opus-5-5"
    with pytest.raises(urllib.error.HTTPError) as exc:
        _get(server + "/api/session?client=claude&id=missing")
    assert exc.value.code == 404


def test_agent_asset_endpoints(server, app_home, tmp_path, monkeypatch):
    # 用临时 HOME 避免读到真实机器上的配置文件
    from tokenpanel import config

    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setattr(config, "HOME", home)
    monkeypatch.setattr(config, "CONFIG_ROOTS", {k: home / ("." + k) for k in ("claude", "qoder-cn", "qoder", "dsh", "workbuddy", "codex", "codebuddy", "copilot", "gemini", "kimi", "zcode", "opencode")})
    monkeypatch.setattr(config, "SOURCES", {**config.SOURCES, "ccswitch": home / "missing.db"})
    sk = home / ".claude" / "skills" / "demo"
    sk.mkdir(parents=True)
    (sk / "SKILL.md").write_text("---\nname: Demo\ndescription: 演示技能\n---\n正文", encoding="utf-8")

    code, body, _ = _get(server + "/api/skills")
    data = json.loads(body)
    assert code == 200 and data["count"] == 1
    path = data["items"][0]["installs"][0]["path"]

    code, body, _ = _get(server + "/api/skill?path=" + urllib.parse.quote(path))
    assert code == 200 and "演示技能" in json.loads(body)["content"]
    with pytest.raises(urllib.error.HTTPError) as exc:
        _get(server + "/api/skill?path=" + urllib.parse.quote(str(home / ".claude" / "settings.json")))
    assert exc.value.code == 404

    for ep in ("/api/mcp", "/api/plugins", "/api/prompts"):
        code, body, _ = _get(server + ep)
        assert code == 200 and "items" in json.loads(body)

    monkeypatch.setattr(agents, "agents_overview", lambda: {"clients": [], "summary": {"clients_total": 0}})
    code, body, _ = _get(server + "/api/agents")
    assert code == 200 and json.loads(body)["clients"] == []


def test_health_lite_and_export_with_client(server):
    _seed()
    lite = json.loads(_get(server + "/api/health?lite=1")[1])
    assert "data_version" in lite and "watcher" in lite and "scan" in lite
    full = json.loads(_get(server + "/api/health")[1])
    assert full["events"] == 2
    with urllib.request.urlopen(server + "/api/export?days=0&client=claude", timeout=15) as resp:
        blob = resp.read().decode("utf-8-sig")
    assert "供应商" in blob and "Anthropic" in blob and "dfmodel" not in blob


def test_credit_pricing_endpoints(server):
    with db.session() as conn:
        db.upsert_events(conn, [Adapter.event(
            client="qoder-cn", session_id="q1", event_key="cq1", ts_ms=NOW - 1000,
            project="demo", model="dfmodel", credits=1000, provider="Qoder CN", source="qoder-cn",
        )])
    pricing_doc = json.loads(_get(server + "/api/credits-pricing")[1])
    items = {i["client"]: i for i in pricing_doc["items"]}
    assert items["qoder-cn"]["unit_price"] == 0.04 and items["qoder-cn"]["currency"] == "CNY"
    assert items["qoder"]["unit_price"] == pytest.approx(20 / 1500)

    # 默认资源包口径：1,000 积分 = 40 元
    req = urllib.request.Request(server + "/api/credits-plan?client=qoder-cn&plan=pro", data=b"", method="POST")
    with urllib.request.urlopen(req, timeout=15) as resp:
        out = json.loads(resp.read())
    assert out["ok"] is True and out["info"]["plan"] == "pro"
    assert out["info"]["unit_price"] == pytest.approx(0.0295)

    ov = json.loads(_get(server + "/api/overview?days=0&client=qoder-cn")[1])
    assert ov["credits"] == 1000
    assert ov["cost"] == pytest.approx(29.5 / 7.0, rel=1e-3), "59 元/2000 积分 × 1000 = 29.5 元（按 7.0 汇率折回）"
    row = json.loads(_get(server + "/api/requests?days=0&client=qoder-cn")[1])["rows"][0]
    assert row["cost_src"] == "credit" and row["cost_usd"] == pytest.approx(29.5 / 7.0, rel=1e-3)

    # 非法方案返回 400
    req = urllib.request.Request(server + "/api/credits-plan?client=qoder-cn&plan=bad", data=b"", method="POST")
    with pytest.raises(urllib.error.HTTPError) as exc:
        urllib.request.urlopen(req, timeout=15)
    assert exc.value.code == 400
