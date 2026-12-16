"""Qoder Credits 官方口径换算：默认资源包、订阅方案、自定义单价与库内重算。"""

from __future__ import annotations

import json

import pytest

from tokenpanel import config, db, pricing
from tokenpanel.adapters.base import Adapter

BUNDLED = config.BUNDLE / "pricing.json"


def _use_bundled_pricing(app_home):
    """使用随包发布的 pricing.json（含 credits 官方口径），并固定汇率 6.5。"""
    config.PRICING_PATH.write_text(BUNDLED.read_text(encoding="utf-8"), encoding="utf-8")
    (config.DATA_DIR / "fx.json").write_text(json.dumps({"usd_cny": 6.5}), encoding="utf-8")
    pricing._cache = None


def _seed_qoder(conn):
    db.upsert_events(conn, [
        Adapter.event(client="qoder-cn", session_id="s", event_key="q1", ts_ms=1_700_000_000_000,
                      project=None, model="dfmodel", credits=1000, source="qoder-cn"),
        Adapter.event(client="qoder", session_id="s2", event_key="q2", ts_ms=1_700_000_000_000,
                      project=None, model="dfmodel", credits=1500, source="qoder"),
        Adapter.event(client="claude", session_id="s3", event_key="c1", ts_ms=1_700_000_000_000,
                      project="p", model="known-model", input_tokens=1_000_000, output_tokens=0),
        Adapter.event(client="claude", session_id="s3", event_key="c2", ts_ms=1_700_000_000_000,
                      project="p", model="mystery-model", input_tokens=100, output_tokens=0),
    ])


def test_default_official_rates(app_home):
    _use_bundled_pricing(app_home)
    info = pricing.credit_price_info("qoder-cn")
    assert info["plan"] == "addon_1000"
    assert info["currency"] == "CNY"
    assert info["unit_price"] == pytest.approx(0.04), "官方个人资源包 40 元 / 1,000 Credits"
    assert info["unit_price_cny"] == pytest.approx(0.04)
    assert info["unit_price_usd"] == pytest.approx(0.04 / 6.5, rel=1e-4)
    assert pricing.credit_rate("qoder-cn") == pytest.approx(0.04 / 6.5)
    names = {p["id"]: p for p in info["plans"]}
    assert names["pro"]["unit_price_cny"] == pytest.approx(0.0295)
    assert names["pro_plus"]["unit_price_cny"] == pytest.approx(169 / 6000, abs=1e-6)
    assert names["ultra"]["unit_price_cny"] == pytest.approx(559 / 20000)
    assert names["teams"]["unit_price_cny"] == pytest.approx(0.033)
    assert any("help.aliyun.com" in s["url"] for s in info["sources"])

    intl = pricing.credit_price_info("qoder")
    assert intl["plan"] == "addon_1500"
    assert intl["currency"] == "USD"
    assert intl["unit_price"] == pytest.approx(20 / 1500)
    assert pricing.credit_rate("qoder") == pytest.approx(20 / 1500)


def test_recalc_converts_credits_to_cost(app_home, sample_pricing):
    _use_bundled_pricing(app_home)
    # 补齐测试模型价格，验证普通 token 计价不受影响
    data = pricing.load(force=True)
    data["models"]["known-model"] = {"input": 2.0, "output": 0.0, "cache_read": 0, "cache_write": 0}
    config.PRICING_PATH.write_text(json.dumps(data), encoding="utf-8")
    pricing._cache = None

    with db.session() as conn:
        _seed_qoder(conn)
        pricing.recalc(conn)
        rows = {r["event_key"]: r for r in conn.execute(
            "SELECT event_key, cost_usd, cost_src FROM usage_event"
        )}
        assert rows["q1"]["cost_src"] == "credit"
        assert rows["q1"]["cost_usd"] == pytest.approx(40 / 6.5), "1,000 积分 = 40 元"
        assert rows["q2"]["cost_src"] == "credit"
        assert rows["q2"]["cost_usd"] == pytest.approx(20.0), "1,500 积分 = 20 美元"
        assert rows["c1"]["cost_src"] == "priced"
        assert rows["c1"]["cost_usd"] == pytest.approx(2.0)

        # 仅用积分计费的 Qoder 模型不算「未定价」
        unpriced = pricing.unpriced_models(conn)
        assert "dfmodel" not in unpriced
        assert "known-model" not in unpriced
        assert "mystery-model" in unpriced


def test_switch_plan_and_custom_price(app_home):
    _use_bundled_pricing(app_home)
    with db.session() as conn:
        _seed_qoder(conn)
    # 切换到 Pro 方案：59 元 / 2,000 Credits
    info = pricing.set_credit_plan("qoder-cn", "pro")
    assert info["plan"] == "pro" and info["unit_price"] == pytest.approx(0.0295)
    with db.session() as conn:
        cost = conn.execute("SELECT cost_usd FROM usage_event WHERE event_key='q1'").fetchone()[0]
        assert cost == pytest.approx(29.5 / 6.5)
    saved = json.loads(config.PRICING_PATH.read_text(encoding="utf-8"))
    assert saved["credits"]["qoder-cn"]["plan"] == "pro"

    # 自定义单价 0.05 元 / 积分
    info = pricing.set_credit_plan("qoder-cn", "custom", 0.05)
    assert info["plan"] == "custom" and info["unit_price"] == pytest.approx(0.05)
    with db.session() as conn:
        cost = conn.execute("SELECT cost_usd FROM usage_event WHERE event_key='q1'").fetchone()[0]
        assert cost == pytest.approx(50 / 6.5)

    # 国际版按美元方案
    info = pricing.set_credit_plan("qoder", "pro")
    assert info["unit_price"] == pytest.approx(0.01)
    with db.session() as conn:
        cost = conn.execute("SELECT cost_usd FROM usage_event WHERE event_key='q2'").fetchone()[0]
        assert cost == pytest.approx(15.0), "1,500 积分 × $0.01"

    with pytest.raises(ValueError):
        pricing.set_credit_plan("qoder-cn", "nope")
    with pytest.raises(ValueError):
        pricing.set_credit_plan("qoder-cn", "custom", -1)
    with pytest.raises(ValueError):
        pricing.set_credit_plan("unknown-client", "pro")


def test_merge_pricing_backfills_credits_for_old_file(app_home, sample_pricing):
    # sample_pricing 写入了只有 models 的旧版 pricing.json
    assert "credits" not in json.loads(config.PRICING_PATH.read_text(encoding="utf-8"))
    config.ensure_dirs()
    merged = json.loads(config.PRICING_PATH.read_text(encoding="utf-8"))
    assert merged["credits"]["qoder-cn"]["plan"] == "addon_1000"
    assert "pro_plus" in merged["credits"]["qoder-cn"]["plans"]
    # 旧文件里的用户模型价格保留
    assert merged["models"]["claude-3"]["input"] == 3.0


def test_recursive_merge_preserves_selected_plan(app_home):
    base = json.loads(BUNDLED.read_text(encoding="utf-8"))
    base["models"]["my-custom-model"] = {"input": 1.0, "output": 2.0}
    base["credits"]["qoder-cn"]["plan"] = "ultra"
    config.PRICING_PATH.write_text(json.dumps(base), encoding="utf-8")
    config.ensure_dirs()
    merged = json.loads(config.PRICING_PATH.read_text(encoding="utf-8"))
    assert merged["credits"]["qoder-cn"]["plan"] == "ultra"
    assert merged["models"]["my-custom-model"]["input"] == 1.0
