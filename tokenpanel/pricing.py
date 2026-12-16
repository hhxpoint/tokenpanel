"""成本回算。

原则：宁可显示「未定价」，也不臆造金额。
匹配顺序：免费模型 → 精确 → 前缀 → 包含。全部未命中则返回 None，
由面板标成「未定价」，并在 report 里提示补价格表。

Qoder 的 Credits 按 pricing.json 的 `credits` 段（官方公开定价）折算为成本：
- Qoder CN：官方个人资源包 40 元 / 1,000 Credits（默认），可切换为订阅方案有效单价
- Qoder 国际版：官方个人资源包 20 美元 / 1,500 Credits（默认），可切换方案
- 统一以 USD 存入 usage_event.cost_usd（cost_src='credit'），展示时再按汇率折算
"""

from __future__ import annotations

import json
import os
import sqlite3

from . import config

FREE = {"input": 0.0, "output": 0.0, "cache_read": 0.0, "cache_write": 0.0}
CREDIT_CLIENTS = ("qoder-cn", "qoder")

_cache: dict | None = None


def load(force: bool = False) -> dict:
    global _cache
    if _cache is not None and not force:
        return _cache
    try:
        _cache = json.loads(config.PRICING_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        _cache = {"models": {}}
    return _cache


def resolve(model: str | None) -> tuple[dict | None, str | None]:
    """返回 (单价, 命中的键)；未命中返回 (None, None)。"""
    table = load()
    models: dict = table.get("models", {})
    if not model:
        return None, None
    name = model.lower()
    # OpenCode 等渠道的免费模型，成本恒为 0
    if "free" in name:
        return FREE, "__free__"
    if name in models:
        return models[name], name

    # 前缀匹配取最长，避免短键抢走更具体的型号
    prefix_hits = [(k, v) for k, v in models.items() if name.startswith(k)]
    if prefix_hits:
        key, price = max(prefix_hits, key=lambda kv: len(kv[0]))
        return price, key

    # 包含匹配同样取最长
    contains_hits = [(k, v) for k, v in models.items() if k in name]
    if contains_hits:
        key, price = max(contains_hits, key=lambda kv: len(kv[0]))
        return price, key

    return None, None


def cost_of(model: str | None, inp: int, out: int, cache_read: int, cache_write: int) -> float | None:
    p, _ = resolve(model)
    if p is None:
        return None
    return (
        inp * float(p.get("input", 0))
        + out * float(p.get("output", 0))
        + cache_read * float(p.get("cache_read", 0))
        + cache_write * float(p.get("cache_write", 0))
    ) / 1_000_000


def unpriced_models(conn: sqlite3.Connection) -> list[str]:
    """有模型名但价格表没覆盖的型号——这些补价格就有意义。

    仅靠 Qoder Credits 计费的记录（token 为 0）不算未定价：
    它们的成本已按官方积分单价折算。
    """
    rows = conn.execute(
        """SELECT DISTINCT model FROM usage_event
           WHERE model IS NOT NULL AND model != ''
             AND NOT (client IN ('qoder-cn','qoder') AND credits IS NOT NULL AND credits > 0)"""
    ).fetchall()
    return sorted(m for (m,) in rows if resolve(m)[0] is None)


def unnamed_stats(conn: sqlite3.Connection) -> dict:
    """日志里没有记录模型名的记录——补价格也没用，需要如实说明。"""
    row = conn.execute(
        """SELECT COUNT(*) AS n,
                  COALESCE(SUM(input+output+cache_read+cache_write),0) AS tokens
           FROM usage_event WHERE model IS NULL OR model = ''"""
    ).fetchone()
    return {"count": row["n"], "tokens": row["tokens"]}


# ---------------------------------------------------------------- Credits 换算

def credit_config() -> dict:
    data = load().get("credits")
    return data if isinstance(data, dict) else {}


def _fx_usd_cny() -> float:
    """读取本地汇率缓存（不发网络请求），无有效缓存时用内置参考值。"""
    env = os.environ.get("TP_USD_CNY", "").strip()
    if env:
        try:
            r = float(env)
            if 5.0 < r < 9.0:
                return r
        except ValueError:
            pass
    try:
        data = json.loads((config.DATA_DIR / "fx.json").read_text(encoding="utf-8"))
        r = float(data.get("usd_cny"))
        if 5.0 < r < 9.0:
            return r
    except (OSError, json.JSONDecodeError, TypeError, ValueError):
        pass
    return 7.0


def _unit_price(cfg: dict) -> tuple[float | None, str, dict | None]:
    """返回 (每积分原币单价, 使用中的方案 id, 方案配置)。"""
    currency = str(cfg.get("currency") or "USD").upper()
    raw_plans = cfg.get("plans")
    plans: dict = raw_plans if isinstance(raw_plans, dict) else {}
    plan_id = str(cfg.get("plan") or "").strip()
    if plan_id == "custom":
        raw_price = cfg.get("custom_price")
        price = 0.0
        if isinstance(raw_price, (int, float)):
            price = float(raw_price)
        elif isinstance(raw_price, str) and raw_price.strip():
            try:
                price = float(raw_price)
            except ValueError:
                price = 0.0
        if price > 0:
            return price, "custom", {"name": "自定义单价", "price": price, "credits": 1, "currency": currency}
        plan_id = ""
    plan = plans.get(plan_id) if plan_id else None
    if not isinstance(plan, dict):
        plan = next((p for p in plans.values() if isinstance(p, dict)), None)
        plan_id = str(next((k for k, p in plans.items() if p is plan), "")) if plan else ""
    if not isinstance(plan, dict):
        return None, plan_id, None
    try:
        credits = float(plan.get("credits") or 0)
        price = float(plan.get("price") or 0)
    except (TypeError, ValueError):
        return None, plan_id, None
    if credits <= 0 or price < 0:
        return None, plan_id, None
    return price / credits, plan_id, plan


def credit_rate(client: str) -> float | None:
    """每 1 Credit 折合多少 USD（按当前选择的官方换算口径）。"""
    cfg = credit_config().get(client)
    if not isinstance(cfg, dict):
        return None
    unit, _plan_id, _plan = _unit_price(cfg)
    if unit is None:
        return None
    currency = str(cfg.get("currency") or "USD").upper()
    if currency == "CNY":
        return unit / _fx_usd_cny()
    return unit


def credit_cost(client: str, credits: float | None) -> float | None:
    if not credits or credits <= 0:
        return None
    rate = credit_rate(client)
    if rate is None:
        return None
    return float(credits) * rate


def credit_price_info(client: str) -> dict | None:
    """给界面用的完整换算信息：当前口径、单位价格、可选方案与官方来源。"""
    cfg = credit_config().get(client)
    if not isinstance(cfg, dict):
        return None
    currency = str(cfg.get("currency") or "USD").upper()
    symbol = "¥" if currency == "CNY" else "$"
    unit, plan_id, plan = _unit_price(cfg)
    fx = _fx_usd_cny()
    rate_usd = credit_rate(client)
    unit_cny = (unit if currency == "CNY" else (unit * fx if unit is not None else None))
    unit_usd = (unit / fx if currency == "CNY" and unit is not None else unit)
    plans = []
    for pid, p in (cfg.get("plans") or {}).items():
        if not isinstance(p, dict):
            continue
        try:
            credits = float(p.get("credits") or 0)
            price = float(p.get("price") or 0)
        except (TypeError, ValueError):
            continue
        unit_p = price / credits if credits > 0 else None
        plans.append({
            "id": pid,
            "name": str(p.get("name") or pid),
            "credits": credits,
            "price": price,
            "validity": str(p.get("validity") or ""),
            "note": str(p.get("note") or ""),
            "source": str(p.get("source") or ""),
            "unit_price": round(unit_p, 8) if unit_p is not None else None,
            "unit_price_cny": round(unit_p if currency == "CNY" else (unit_p * fx if unit_p is not None else 0), 6) if unit_p is not None else None,
            "unit_price_usd": round(unit_p / fx if currency == "CNY" else unit_p, 6) if unit_p is not None else None,
            "selected": pid == plan_id and plan_id != "custom",
        })
    custom_price = None
    raw_custom = cfg.get("custom_price")
    if isinstance(raw_custom, (int, float)):
        custom_price = float(raw_custom)
    elif isinstance(raw_custom, str) and raw_custom.strip():
        try:
            custom_price = float(raw_custom)
        except ValueError:
            custom_price = None
    return {
        "client": client,
        "label": str(cfg.get("label") or client),
        "currency": currency,
        "symbol": symbol,
        "plan": plan_id or str(cfg.get("plan") or ""),
        "plan_name": str((plan or {}).get("name") or ""),
        "custom_price": custom_price,
        "unit_price": round(unit, 8) if unit is not None else None,
        "unit_price_cny": round(unit_cny, 6) if unit_cny is not None else None,
        "unit_price_usd": round(unit_usd, 8) if unit_usd is not None else None,
        "rate_usd": rate_usd,
        "fx_usd_cny": fx,
        "note": str(cfg.get("note") or ""),
        "sources": cfg.get("sources") or [],
        "plans": plans,
        "updated": str(load().get("credits", {}).get("_updated") or ""),
    }


def all_credit_pricing() -> dict:
    items = []
    for client in credit_config():
        if client.startswith("_"):
            continue
        info = credit_price_info(client)
        if info:
            items.append(info)
    return {
        "items": items,
        "note": str(credit_config().get("_note") or ""),
        "updated": str(credit_config().get("_updated") or ""),
        "fx_usd_cny": _fx_usd_cny(),
    }


def set_credit_plan(client: str, plan: str, custom_price: float | None = None) -> dict:
    """切换积分的官方换算口径并立即重算库里成本。"""
    data = load(force=True)
    credits = data.get("credits")
    if not isinstance(credits, dict) or not isinstance(credits.get(client), dict):
        raise ValueError(f"未知的积分客户端：{client}")
    cfg = credits[client]
    raw_plans = cfg.get("plans")
    plans: dict = raw_plans if isinstance(raw_plans, dict) else {}
    plan = (plan or "").strip()
    if plan == "custom":
        if custom_price is None or not (0 < float(custom_price) <= 100000):
            raise ValueError("自定义单价必须大于 0")
        cfg["plan"] = "custom"
        cfg["custom_price"] = float(custom_price)
    elif plan in plans:
        cfg["plan"] = plan
    else:
        raise ValueError(f"未知的方案：{plan}")
    # 写回用户价格文件（保留其他字段）
    try:
        raw = json.loads(config.PRICING_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        raw = data
    raw.setdefault("credits", {})[client] = cfg
    config.PRICING_PATH.write_text(json.dumps(raw, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    load(force=True)
    from . import db

    with db.session() as conn:
        recalc(conn)
    info = credit_price_info(client)
    if info is None:
        raise ValueError("积分配置不可用")
    return info


def recalc(conn: sqlite3.Connection) -> int:
    """按当前价格表与积分口径重算。

    - Qoder / Qoder CN 有 Credits 的记录：按积分口径折算（cost_src='credit'）
    - 源端原生成本（cost_src='native'）不动；未定价模型保持 NULL
    """
    updated = 0
    for client in CREDIT_CLIENTS:
        rate = credit_rate(client)
        if rate is None:
            continue
        cur = conn.execute(
            "UPDATE usage_event SET cost_usd = ROUND(credits * ?, 10), cost_src = 'credit' "
            "WHERE client = ? AND credits IS NOT NULL AND credits > 0",
            (rate, client),
        )
        updated += cur.rowcount or 0

    rows = conn.execute(
        """SELECT rowid, model, input, output, cache_read, cache_write
           FROM usage_event
           WHERE cost_src IS NULL OR cost_src = 'priced'"""
    ).fetchall()
    updates = []
    for rowid, model, inp, outp, cr, cw in rows:
        cost = cost_of(model, inp, outp, cr, cw)
        if cost is not None:
            updates.append((cost, rowid))
    conn.executemany(
        "UPDATE usage_event SET cost_usd=?, cost_src='priced' WHERE rowid=?", updates
    )
    return updated + len(updates)
