"""分析查询层：概览、趋势、热力图、维度聚合、请求日志与会话。"""

from __future__ import annotations

import time

from tokenpanel import analytics, db
from tokenpanel.adapters.base import Adapter

NOW = int(time.time() * 1000)
DAY = 86_400_000


def _ev(client, key, ts, *, model="m1", provider="P", inp=100, out=20, cr=0, cw=0,
        cost=0.5, credits=None, latency=None, first=None, status="ok", session="s1", project="proj"):
    return Adapter.event(
        client=client, session_id=session, event_key=key, ts_ms=ts, project=project, model=model,
        input_tokens=inp, output_tokens=out, cache_read=cr, cache_write=cw,
        cost_usd=None, provider=provider, credits=credits,
        latency_ms=latency, first_token_ms=first, status=status, source=client,
    )


def _seed(app_home):
    with db.session() as conn:
        db.upsert_events(conn, [
            _ev("claude", "a", NOW - 1 * DAY, model="claude-opus-5-5", provider="Anthropic",
                inp=100, out=50, cr=300, cost=0.5, latency=3000, first=1000),
            _ev("workbuddy", "b", NOW - 2 * DAY, model="glm-5.3", provider="WorkBuddy",
                inp=200, out=100, cr=0, cw=50, cost=0.2, latency=5000, first=2000, status="error",
                session="s2", project="other"),
            _ev("qoder-cn", "c", NOW - 3 * DAY, model="dfmodel", provider="Qoder CN",
                inp=0, out=0, cr=0, cw=0, credits=2.5, session="q1"),
            _ev("claude", "old", NOW - 40 * DAY, model="claude-opus-5-5", provider="Anthropic",
                inp=1000, out=100, cr=0, cost=1.0, session="s_old"),
        ])
        # 历史成本（测试直接给 cost_usd 便于验证聚合；实际由 pricing.recalc 回填）
        conn.execute("UPDATE usage_event SET cost_usd=0.5 WHERE event_key='a'")
        conn.execute("UPDATE usage_event SET cost_usd=0.2 WHERE event_key='b'")
        conn.execute("UPDATE usage_event SET cost_usd=1.0 WHERE event_key='old'")
        db.upsert_sessions(conn, [
            Adapter.session("claude", "s1", "修复登录", "me/app", "claude-opus-5-5", NOW - DAY, NOW - DAY, "claude"),
            Adapter.session("workbuddy", "s2", "优化检索", "me/search", "glm-5.3", NOW - 2 * DAY, NOW - 2 * DAY, "workbuddy"),
        ])


def test_overview_aggregates_and_ratios(app_home):
    _seed(app_home)
    ov = analytics.overview(days=30)
    assert ov["calls"] == 3
    assert ov["tokens"] == (100 + 50 + 300) + (200 + 100 + 0 + 50)
    assert ov["credits"] == 2.5
    # 缓存命中率 = cache_read / (input + cache_read + cache_write)
    assert ov["cache_hit"] == round(300 / (300 + 300 + 50), 4)
    assert ov["success_rate"] == round(2 / 3, 4)
    assert ov["qoder"]["calls"] == 1 and ov["qoder"]["credits"] == 2.5
    assert ov["avg_ttft_ms"] == 1500.0
    # 平均速度 = output / (latency - ttft) 的均值
    speeds = [50 * 1000 / 2000, 100 * 1000 / 3000]
    assert ov["avg_speed"] == round(sum(speeds) / 2, 1)
    # 环比：上一周期（30~60 天前）有 old
    assert ov["prev"]["calls"] == 1 and ov["prev"]["tokens"] == 1100
    assert ov["by_client"][0]["label"]
    by = {c["client"]: c for c in ov["by_client"]}
    assert by["qoder-cn"]["credits"] == 2.5 and by["qoder-cn"]["cost"] == 0

    # 客户端过滤
    only = analytics.overview(days=30, client="workbuddy")
    assert only["calls"] == 1 and only["tokens"] == 350


def test_trend_and_heatmap(app_home):
    _seed(app_home)
    tr = analytics.trend(days=7)
    assert len(tr["days"]) == 7
    assert set(tr["series"]) == {"claude", "workbuddy", "qoder-cn"}
    assert len(tr["series"]["claude"]["tokens"]) == 7
    assert sum(tr["series"]["claude"]["tokens"]) == 450
    assert sum(tr["series"]["qoder-cn"]["credits"]) == 2.5

    hm = analytics.heatmap(days=30)
    assert len(hm["days"]) == 30 and len(hm["tokens"]) == 30 and len(hm["costs"]) == 30
    assert sum(hm["tokens"]) > 0
    assert hm["active"] == 2, "按 Token 统计的活跃日不含仅积分的记录"
    assert hm["credits_total"] == 2.5
    assert sum(hm["costs"]) == 0.7


def test_models_and_providers(app_home):
    _seed(app_home)
    models = analytics.models(days=30)
    top = models[0]
    assert top["model"] == "glm-5.3" or top["model"] == "claude-opus-5-5"
    by = {m["model"]: m for m in models}
    assert by["claude-opus-5-5"]["calls"] == 1
    assert by["claude-opus-5-5"]["clients"] == ["claude"]
    assert by["claude-opus-5-5"]["avg_speed"] == 25.0
    # 按成本升序
    asc = analytics.models(days=30, sort="cost", order="asc")
    assert asc[0]["model"] == "glm-5.3" and asc[-1]["model"] == "dfmodel"

    provs = analytics.providers(days=30)
    names = {p["provider"]: p for p in provs}
    assert names["Anthropic"]["calls"] == 1 and names["Anthropic"]["models"] == 1
    assert names["Qoder CN"]["credits"] == 2.5
    assert analytics.models(days=30, q="glm")[0]["model"] == "glm-5.3"


def test_requests_filter_sort_page(app_home):
    _seed(app_home)
    out = analytics.requests(days=30)
    assert out["total"] == 3 and len(out["rows"]) == 3
    # 默认按时间倒序
    assert out["rows"][0]["ts"] >= out["rows"][1]["ts"]
    first = out["rows"][0]
    assert first["speed"] is not None and first["label"]
    assert first["status"] == "ok"

    assert analytics.requests(days=30, client="claude")["total"] == 1
    assert analytics.requests(days=30, status="error")["total"] == 1
    assert analytics.requests(days=30, q="glm")["total"] == 1
    assert analytics.requests(days=30, model="dfmodel")["total"] == 1
    assert analytics.requests(days=30, provider="Anthropic")["total"] == 1

    by_cost = analytics.requests(days=30, sort="cost", order="desc")
    assert by_cost["rows"][0]["cost_usd"] == 0.5
    page = analytics.requests(days=30, sort="ts", order="asc", limit=2, offset=1)
    assert page["total"] == 3 and len(page["rows"]) == 2


def test_sessions_and_detail(app_home):
    _seed(app_home)
    rows = analytics.sessions(days=30)
    by = {(r["client"], r["session_id"]): r for r in rows}
    assert by[("claude", "s1")]["title"] == "修复登录"
    assert by[("workbuddy", "s2")]["title"] == "优化检索"
    assert analytics.sessions(days=30, q="检索")[0]["session_id"] == "s2"
    assert analytics.sessions(days=30, client="qoder-cn")[0]["credits"] == 2.5

    det = analytics.session_detail("claude", "s1")
    assert det and det["calls"] == 1 and det["title"] == "修复登录"
    assert len(det["events"]) == 1 and det["models"][0]["model"] == "claude-opus-5-5"
    assert analytics.session_detail("claude", "nope") is None
