"""分析查询层：两个 HTTP 服务实现共用的一整套聚合查询。

所有查询都基于 usage_event（逐次调用）与 session_meta（会话元信息），
支持 时间范围 / 客户端 / 模型 / 供应商 / 状态 / 关键字 过滤。
"""

from __future__ import annotations

import time
from datetime import datetime, timedelta
from typing import Any

from . import db, registry

DAY_MS = 86_400_000

SPEED_SQL = (
    "AVG(CASE WHEN latency_ms > 0 AND output > 0 "
    "AND (latency_ms - COALESCE(first_token_ms, 0)) > 0 "
    "THEN output * 1000.0 / (latency_ms - COALESCE(first_token_ms, 0)) END)"
)
TTFT_SQL = "AVG(CASE WHEN first_token_ms > 0 THEN first_token_ms END)"
LATENCY_SQL = "AVG(CASE WHEN latency_ms > 0 THEN latency_ms END)"
SUCCESS_SQL = "AVG(CASE WHEN status IS NULL OR status = 'ok' THEN 1.0 ELSE 0.0 END)"
HIT_SQL = (
    "CASE WHEN SUM(input + cache_read + cache_write) > 0 "
    "THEN 1.0 * SUM(cache_read) / SUM(input + cache_read + cache_write) ELSE 0 END"
)
TOKENS_SQL = "SUM(input + output + cache_read + cache_write)"

# 请求日志是逐行查询，排序必须用普通列/表达式，不能套聚合函数
REQUEST_SORT = {
    "ts": "ts", "time": "ts", "model": "model", "name": "model",
    "cost": "cost_usd", "credits": "COALESCE(credits, 0)",
    "tokens": "(input + output + cache_read + cache_write)",
    "input": "input", "output": "output",
    "latency": "latency_ms", "ttft": "first_token_ms",
    "speed": (
        "(CASE WHEN latency_ms > 0 AND output > 0 "
        "AND (latency_ms - COALESCE(first_token_ms, 0)) > 0 "
        "THEN output * 1000.0 / (latency_ms - COALESCE(first_token_ms, 0)) END)"
    ),
}

SORT_COLUMNS = {
    "tokens": TOKENS_SQL,
    "cost": "SUM(cost_usd)",
    "calls": "COUNT(*)",
    "requests": "COUNT(*)",
    "credits": "SUM(COALESCE(credits, 0))",
    "speed": SPEED_SQL,
    "ttft": TTFT_SQL,
    "ts": "ts",
    "time": "ts",
    "model": "model",
    "name": "model",
    "latency": "latency_ms",
    "output": "output",
    "input": "input",
}


def since_ms(days: int) -> int:
    if not days or days <= 0:
        return 0
    return int((time.time() - days * 86400) * 1000)


def _round(value: Any, digits: int = 4) -> float:
    try:
        return round(float(value or 0), digits)
    except (TypeError, ValueError):
        return 0.0


def _opt_round(value: Any, digits: int = 1) -> float | None:
    if value is None:
        return None
    try:
        return round(float(value), digits)
    except (TypeError, ValueError):
        return None


def build_where(
    days: int = 0,
    client: str = "",
    model: str = "",
    provider: str = "",
    status: str = "",
    q: str = "",
    start_ms: int | None = None,
    end_ms: int | None = None,
    prev: bool = False,
    prefix: str = "",
) -> tuple[str, list]:
    """构造 WHERE 子句；prefix 用于带表别名的联表查询（如 'u.'）。"""
    clauses: list[str] = []
    params: list = []

    def col(name: str) -> str:
        return f"{prefix}{name}"

    base = start_ms if start_ms is not None else since_ms(days)
    if days > 0 and end_ms is None:
        span = days * 86400 * 1000
        if prev:
            clauses.append(f"{col('ts')} >= ? AND {col('ts')} < ?")
            params.extend([base - span, base])
        else:
            clauses.append(f"{col('ts')} >= ?")
            params.append(base)
    else:
        if start_ms:
            clauses.append(f"{col('ts')} >= ?")
            params.append(start_ms)
        if end_ms:
            clauses.append(f"{col('ts')} < ?")
            params.append(end_ms)
    if client:
        names = [registry.canonical(c.strip()) for c in client.split(",") if c.strip()]
        if len(names) == 1:
            clauses.append(f"{col('client')} = ?")
            params.append(names[0])
        elif names:
            clauses.append(f"{col('client')} IN (" + ",".join("?" * len(names)) + ")")
            params.extend(names)
    if model:
        clauses.append(f"COALESCE({col('model')}, '(未知)') = ?")
        params.append(model)
    if provider:
        clauses.append(f"COALESCE({col('provider')}, '(未知)') = ?")
        params.append(provider)
    if status:
        if status == "ok":
            clauses.append(f"({col('status')} IS NULL OR {col('status')} = 'ok')")
        elif status == "error":
            clauses.append(f"{col('status')} IS NOT NULL AND {col('status')} != 'ok'")
        else:
            clauses.append(f"{col('status')} = ?")
            params.append(status)
    if q:
        like = f"%{q.strip()}%"
        clauses.append(
            f"(COALESCE({col('model')},'') LIKE ? OR COALESCE({col('provider')},'') LIKE ?"
            f" OR COALESCE({col('project')},'') LIKE ? OR {col('session_id')} LIKE ? OR {col('client')} LIKE ?)"
        )
        params.extend([like] * 5)
    return (" WHERE " + " AND ".join(clauses)) if clauses else "", params


def _meta(row: dict) -> dict:
    m = registry.client_meta(str(row.get("client") or ""))
    row["label"] = m["label"]
    row["color"] = m["color"]
    return row


# ---------------------------------------------------------------- 概览

def overview(days: int = 30, client: str = "") -> dict:
    where, params = build_where(days=days, client=client)
    where_prev, params_prev = build_where(days=days, client=client, prev=True)
    with db.session() as conn:
        row = conn.execute(
            f"""SELECT COUNT(*) AS calls,
                      COALESCE(SUM(input),0) AS input,
                      COALESCE(SUM(output),0) AS output,
                      COALESCE(SUM(cache_read),0) AS cache_read,
                      COALESCE(SUM(cache_write),0) AS cache_write,
                      COALESCE(SUM(reasoning),0) AS reasoning,
                      COALESCE(SUM(cost_usd),0) AS cost,
                      COALESCE(SUM(COALESCE(credits,0)),0) AS credits,
                      COUNT(DISTINCT date(ts/1000,'unixepoch','localtime')) AS active_days,
                      COUNT(DISTINCT client) AS clients,
                      COUNT(DISTINCT project) AS projects,
                      COUNT(DISTINCT session_id) AS sessions,
                      {SUCCESS_SQL} AS success_rate,
                      {SPEED_SQL} AS avg_speed,
                      {TTFT_SQL} AS avg_ttft_ms,
                      {LATENCY_SQL} AS avg_latency_ms,
                      MIN(ts) AS first_ts, MAX(ts) AS last_ts
               FROM usage_event{where}""",
            params,
        ).fetchone()
        by_client_rows = conn.execute(
            f"""SELECT client, COUNT(*) AS calls,
                      SUM(input) AS input, SUM(output) AS output,
                      SUM(cache_read) AS cache_read, SUM(cache_write) AS cache_write,
                      SUM(reasoning) AS reasoning,
                      SUM(input+output+cache_read+cache_write) AS tokens,
                      COALESCE(SUM(cost_usd),0) AS cost,
                      COALESCE(SUM(COALESCE(credits,0)),0) AS credits,
                      MAX(ts) AS last_ts
               FROM usage_event{where}
               GROUP BY client ORDER BY tokens DESC, calls DESC""",
            params,
        ).fetchall()
        credit = conn.execute(
            "SELECT COUNT(*) AS n, COALESCE(SUM(credits),0) AS credits FROM credit_snapshot"
        ).fetchone()
        qoder_rows = conn.execute(
            """SELECT client, COUNT(*) AS calls,
                      SUM(input+output+cache_read+cache_write) AS tokens,
                      SUM(cost_usd) AS cost,
                      SUM(COALESCE(credits,0)) AS credits
               FROM usage_event WHERE client IN ('qoder-cn','qoder')
               GROUP BY client"""
        ).fetchall()
        prev = None
        if days > 0:
            prev = conn.execute(
                f"""SELECT COALESCE(SUM(input+output+cache_read+cache_write),0) AS tokens,
                           COALESCE(SUM(cost_usd),0) AS cost,
                           COUNT(*) AS calls,
                           COALESCE(SUM(COALESCE(credits,0)),0) AS credits
                    FROM usage_event{where_prev}""",
                params_prev,
            ).fetchone()

    d = dict(row)
    d["cache_hit"] = _round(
        (d["cache_read"] or 0) / ((d["input"] or 0) + (d["cache_read"] or 0) + (d["cache_write"] or 0))
        if ((d["input"] or 0) + (d["cache_read"] or 0) + (d["cache_write"] or 0)) else 0,
        4,
    )
    d["tokens"] = (d["input"] or 0) + (d["output"] or 0) + (d["cache_read"] or 0) + (d["cache_write"] or 0)
    d["cost"] = _round(d["cost"])
    d["credits"] = _round(d["credits"], 2)
    d["success_rate"] = _round(d["success_rate"], 4) if d["success_rate"] is not None else None
    d["avg_speed"] = _opt_round(d["avg_speed"], 1)
    d["avg_ttft_ms"] = _opt_round(d["avg_ttft_ms"], 0)
    d["avg_latency_ms"] = _opt_round(d["avg_latency_ms"], 0)
    d["by_client"] = [_meta(dict(r)) for r in by_client_rows]
    d["workbuddy"] = {"sessions": credit["n"], "credits": round(credit["credits"] or 0, 2)}
    qoder: dict[str, Any] = {"calls": 0, "tokens": 0, "cost": 0.0, "credits": 0.0, "editions": []}
    for r in qoder_rows:
        qoder["calls"] += r["calls"]
        qoder["tokens"] += r["tokens"] or 0
        qoder["cost"] += r["cost"] or 0
        qoder["credits"] += r["credits"] or 0
        qoder["editions"].append({"client": r["client"], "label": registry.label_of(r["client"]),
                                  "calls": r["calls"], "tokens": r["tokens"] or 0,
                                  "credits": round(r["credits"] or 0, 2)})
    qoder["cost"] = round(qoder["cost"], 4)
    qoder["credits"] = round(qoder["credits"], 2)
    d["qoder"] = qoder
    d["prev"] = (
        {
            "tokens": prev["tokens"],
            "cost": round(prev["cost"], 4),
            "calls": prev["calls"],
            "credits": round(prev["credits"], 2),
        }
        if prev is not None else None
    )
    return d


# ---------------------------------------------------------------- 趋势 / 热力图

def trend(days: int = 30, client: str = "", metric: str = "tokens") -> dict:
    where, params = build_where(days=days, client=client)
    today = datetime.now().date()
    if days and days > 0:
        start_day = today - timedelta(days=days - 1)
    else:
        with db.session() as conn:
            row = conn.execute(
                f"SELECT MIN(ts) AS mn FROM usage_event{where}", params
            ).fetchone()
        if row and row["mn"]:
            start_day = datetime.fromtimestamp(int(row["mn"]) / 1000).date()
        else:
            start_day = today - timedelta(days=29)
    labels = [(start_day + timedelta(days=i)).isoformat() for i in range((today - start_day).days + 1)]
    with db.session() as conn:
        rows = conn.execute(
            f"""SELECT client, date(ts/1000,'unixepoch','localtime') AS day,
                      SUM(input+output+cache_read+cache_write) AS tokens,
                      SUM(output) AS output,
                      SUM(cost_usd) AS cost,
                      COUNT(*) AS calls,
                      SUM(COALESCE(credits,0)) AS credits
               FROM usage_event{where}
               GROUP BY client, day ORDER BY day""",
            params,
        ).fetchall()
    index = {(r["client"], r["day"]): r for r in rows}
    clients = sorted({r["client"] for r in rows})
    series: dict[str, dict[str, list[float]]] = {}
    for c in clients:
        item: dict[str, list[float]] = {"tokens": [], "cost": [], "calls": [], "credits": [], "output": []}
        for day in labels:
            r = index.get((c, day))
            item["tokens"].append(float(r["tokens"] or 0) if r else 0.0)
            item["cost"].append(round(float(r["cost"] or 0), 4) if r else 0.0)
            item["calls"].append(int(r["calls"] or 0) if r else 0)
            item["credits"].append(round(float(r["credits"] or 0), 2) if r else 0.0)
            item["output"].append(int(r["output"] or 0) if r else 0)
        series[c] = item
    return {"days": labels, "series": series, "metric": metric}


def heatmap(days: int = 365, client: str = "", metric: str = "tokens") -> dict:
    """按本地日期返回连续 N 天的每日消耗，缺失日补 0。"""
    days = max(7, min(int(days or 365), 730))
    where, params = build_where(days=0, client=client)
    with db.session() as conn:
        rows = conn.execute(
            f"""SELECT date(ts/1000,'unixepoch','localtime') AS d,
                      SUM(input+output+cache_read+cache_write) AS tokens,
                      SUM(cost_usd) AS cost,
                      COUNT(*) AS calls,
                      SUM(COALESCE(credits,0)) AS credits
               FROM usage_event{where} GROUP BY d""",
            params,
        ).fetchall()
    totals = {r["d"]: r for r in rows}
    today = datetime.now().date()
    start = today - timedelta(days=days - 1)
    labels: list[str] = []
    tokens: list[int] = []
    costs: list[float] = []
    calls: list[int] = []
    credits: list[float] = []
    cur = start
    while cur <= today:
        key = cur.isoformat()
        r = totals.get(key)
        labels.append(key)
        tokens.append(int(r["tokens"] or 0) if r else 0)
        costs.append(round(float(r["cost"] or 0), 4) if r else 0.0)
        calls.append(int(r["calls"] or 0) if r else 0)
        credits.append(round(float(r["credits"] or 0), 2) if r else 0.0)
        cur += timedelta(days=1)
    values = costs if metric == "cost" else (credits if metric == "credits" else tokens)
    active = sum(1 for v in values if v > 0)
    return {
        "days": labels,
        "values": values,
        "tokens": tokens,
        "costs": costs,
        "calls": calls,
        "credits": credits,
        "active": active,
        "peak": max(values) if values else 0,
        "total": sum(tokens),
        "cost_total": round(sum(costs), 4),
        "credits_total": round(sum(credits), 2),
        "span": days,
        "metric": metric,
    }


# ---------------------------------------------------------------- 维度聚合

def _group_rows(conn, where: str, params: list, group_expr: str, extra: str = "", limit: int = 500):
    return conn.execute(
        f"""SELECT {group_expr} AS name,
                   GROUP_CONCAT(DISTINCT client) AS clients,
                   COUNT(*) AS calls,
                   SUM(input) AS input, SUM(output) AS output,
                   SUM(cache_read) AS cache_read, SUM(cache_write) AS cache_write,
                   SUM(reasoning) AS reasoning,
                   {TOKENS_SQL} AS tokens,
                   SUM(cost_usd) AS cost,
                   SUM(COALESCE(credits,0)) AS credits,
                   {HIT_SQL} AS cache_hit,
                   {SUCCESS_SQL} AS success_rate,
                   {SPEED_SQL} AS avg_speed,
                   {TTFT_SQL} AS avg_ttft_ms,
                   {LATENCY_SQL} AS avg_latency_ms,
                   MAX(ts) AS last_ts
                   {extra}
            FROM usage_event{where}
            GROUP BY {group_expr}""",
        params,
    ).fetchall()


def _decorate_group(rows) -> list[dict]:
    out: list[dict] = []
    for r in rows:
        d = dict(r)
        clients = [c for c in str(d.get("clients") or "").split(",") if c]
        d["clients"] = clients
        d["client_meta"] = [{"id": c, "label": registry.label_of(c), "color": registry.color_of(c)} for c in clients]
        d.pop("label", None)
        d["tokens"] = int(d.get("tokens") or 0)
        d["calls"] = int(d.get("calls") or 0)
        d["cost"] = _round(d.get("cost"))
        d["credits"] = _round(d.get("credits"), 2)
        d["cache_hit"] = _round(d.get("cache_hit"), 4)
        d["success_rate"] = _round(d.get("success_rate"), 4) if d.get("success_rate") is not None else None
        d["avg_speed"] = _opt_round(d.get("avg_speed"), 1)
        d["avg_ttft_ms"] = _opt_round(d.get("avg_ttft_ms"), 0)
        d["avg_latency_ms"] = _opt_round(d.get("avg_latency_ms"), 0)
        out.append(d)
    return out


def models(
    days: int = 30, client: str = "", q: str = "", sort: str = "tokens", order: str = "desc",
) -> list[dict]:
    where, params = build_where(days=days, client=client)
    if q:
        where += (" AND " if " WHERE " in where else " WHERE ") + "COALESCE(model,'(未知)') LIKE ?"
        params.append(f"%{q.strip()}%")
    col = SORT_COLUMNS.get(sort, TOKENS_SQL)
    direction = "ASC" if str(order).lower() == "asc" else "DESC"
    with db.session() as conn:
        rows = conn.execute(
            f"""SELECT COALESCE(model, '(未知)') AS model,
                       GROUP_CONCAT(DISTINCT client) AS clients,
                       GROUP_CONCAT(DISTINCT COALESCE(provider,'')) AS providers,
                       COUNT(*) AS calls,
                       SUM(input) AS input, SUM(output) AS output,
                       SUM(cache_read) AS cache_read, SUM(cache_write) AS cache_write,
                       SUM(reasoning) AS reasoning,
                       {TOKENS_SQL} AS tokens,
                       SUM(cost_usd) AS cost,
                       SUM(COALESCE(credits,0)) AS credits,
                       {HIT_SQL} AS cache_hit,
                       {SUCCESS_SQL} AS success_rate,
                       {SPEED_SQL} AS avg_speed,
                       {TTFT_SQL} AS avg_ttft_ms,
                       {LATENCY_SQL} AS avg_latency_ms,
                       MAX(ts) AS last_ts
                FROM usage_event{where}
                GROUP BY COALESCE(model, '(未知)')
                ORDER BY ({col} IS NULL) ASC, {col} {direction}
                LIMIT 200""",
            params,
        ).fetchall()
    out = _decorate_group(rows)
    for d in out:
        d["model"] = d.get("model") or "(未知)"
        d["providers"] = [p for p in str(d.get("providers") or "").split(",") if p]
    return out


def providers(
    days: int = 30, client: str = "", q: str = "", sort: str = "tokens", order: str = "desc",
) -> list[dict]:
    where, params = build_where(days=days, client=client)
    if q:
        where += (" AND " if " WHERE " in where else " WHERE ") + "COALESCE(provider,'(未知)') LIKE ?"
        params.append(f"%{q.strip()}%")
    col = SORT_COLUMNS.get(sort, TOKENS_SQL)
    direction = "ASC" if str(order).lower() == "asc" else "DESC"
    with db.session() as conn:
        rows = conn.execute(
            f"""SELECT COALESCE(provider, '(未知)') AS provider,
                       GROUP_CONCAT(DISTINCT client) AS clients,
                       COUNT(DISTINCT COALESCE(model,'')) AS models,
                       COUNT(*) AS calls,
                       SUM(input) AS input, SUM(output) AS output,
                       SUM(cache_read) AS cache_read, SUM(cache_write) AS cache_write,
                       SUM(reasoning) AS reasoning,
                       {TOKENS_SQL} AS tokens,
                       SUM(cost_usd) AS cost,
                       SUM(COALESCE(credits,0)) AS credits,
                       {HIT_SQL} AS cache_hit,
                       {SUCCESS_SQL} AS success_rate,
                       {SPEED_SQL} AS avg_speed,
                       {TTFT_SQL} AS avg_ttft_ms,
                       {LATENCY_SQL} AS avg_latency_ms,
                       MAX(ts) AS last_ts
                FROM usage_event{where}
                GROUP BY COALESCE(provider, '(未知)')
                ORDER BY ({col} IS NULL) ASC, {col} {direction}
                LIMIT 200""",
            params,
        ).fetchall()
    out = _decorate_group(rows)
    for d in out:
        d["provider"] = d.get("provider") or "(未知)"
    return out


def speed_of(output: int, latency_ms: int | None, first_token_ms: int | None) -> float | None:
    if not latency_ms or latency_ms <= 0 or not output:
        return None
    gen = latency_ms - (first_token_ms or 0)
    if gen <= 0:
        gen = latency_ms
    if gen <= 0:
        return None
    return round(output * 1000.0 / gen, 1)


def _event_dict(r) -> dict:
    d = dict(r)
    d["tokens"] = (d.get("input") or 0) + (d.get("output") or 0) + (d.get("cache_read") or 0) + (d.get("cache_write") or 0)
    tokens_in = (d.get("input") or 0) + (d.get("cache_read") or 0) + (d.get("cache_write") or 0)
    d["cache_hit"] = round((d.get("cache_read") or 0) / tokens_in, 4) if tokens_in else 0.0
    d["speed"] = speed_of(int(d.get("output") or 0), d.get("latency_ms"), d.get("first_token_ms"))
    d["cost"] = _round(d.get("cost_usd"))
    d["status"] = d.get("status") or "ok"
    return _meta(d)


def requests(
    days: int = 30, client: str = "", model: str = "", provider: str = "",
    status: str = "", q: str = "", sort: str = "ts", order: str = "desc",
    limit: int = 50, offset: int = 0,
) -> dict:
    limit = max(1, min(int(limit or 50), 500))
    offset = max(0, int(offset or 0))
    where, params = build_where(days=days, client=client, model=model, provider=provider, status=status, q=q)
    col = REQUEST_SORT.get(sort, "ts")
    direction = "ASC" if str(order).lower() == "asc" else "DESC"
    with db.session() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM usage_event{where}", params).fetchone()[0]
        rows = conn.execute(
            f"""SELECT ts, client, session_id, project, model, provider,
                       input, output, cache_read, cache_write, reasoning,
                       cost_usd, cost_src, credits, latency_ms, first_token_ms,
                       status, source, precision
                FROM usage_event{where}
                ORDER BY ({col} IS NULL) ASC, {col} {direction}, ts DESC
                LIMIT ? OFFSET ?""",
            [*params, limit, offset],
        ).fetchall()
    return {"total": int(total), "rows": [_event_dict(r) for r in rows], "limit": limit, "offset": offset}


def projects(days: int = 30, client: str = "") -> list[dict]:
    where, params = build_where(days=days, client=client)
    with db.session() as conn:
        rows = conn.execute(
            f"""SELECT client, COALESCE(project,'(未知)') AS project,
                       SUM(input+output+cache_read+cache_write) AS tokens,
                       SUM(cost_usd) AS cost,
                       SUM(COALESCE(credits,0)) AS credits,
                       MAX(ts) AS last_ts, COUNT(*) AS calls
                FROM usage_event{where}
                GROUP BY client, project ORDER BY tokens DESC LIMIT 40""",
            params,
        ).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["cost"] = _round(d.get("cost"))
        d["credits"] = _round(d.get("credits"), 2)
        out.append(_meta(d))
    return out


def sessions(days: int = 30, client: str = "", q: str = "", limit: int = 60) -> list[dict]:
    where, params = build_where(days=days, client=client, prefix="u.")
    limit = max(1, min(int(limit or 60), 500))
    needle = q.strip().lower() if q else ""
    with db.session() as conn:
        rows = conn.execute(
            f"""SELECT u.client, u.session_id,
                       m.title AS title, m.project AS meta_project,
                       COALESCE(MAX(u.project), m.project) AS project,
                       MAX(u.model) AS model,
                       MIN(u.ts) AS start_ts, MAX(u.ts) AS end_ts,
                       COUNT(*) AS calls,
                       SUM(u.input+u.output+u.cache_read+u.cache_write) AS tokens,
                       SUM(u.output) AS output,
                       SUM(u.cost_usd) AS cost,
                       SUM(COALESCE(u.credits,0)) AS credits
                FROM usage_event u
                LEFT JOIN session_meta m
                  ON m.client = u.client AND m.session_id = u.session_id
                {where}
                GROUP BY u.client, u.session_id
                ORDER BY end_ts DESC LIMIT ?""",
            [*params, limit if not needle else 2000],
        ).fetchall()
    out: list[dict] = []
    for r in rows:
        d = dict(r)
        if needle and needle not in " ".join(
            str(x or "") for x in (d.get("title"), d.get("project"), d.get("session_id"), d.get("model"))
        ).lower():
            continue
        d["cost"] = _round(d.get("cost"))
        d["credits"] = _round(d.get("credits"), 2)
        d["tokens"] = int(d.get("tokens") or 0)
        out.append(_meta(d))
        if len(out) >= limit:
            break
    return out


def session_detail(client: str, session_id: str, limit: int = 300) -> dict | None:
    limit = max(1, min(int(limit or 300), 1000))
    with db.session() as conn:
        meta_row = conn.execute(
            "SELECT * FROM session_meta WHERE client=? AND session_id=?", (client, session_id)
        ).fetchone()
        agg = conn.execute(
            """SELECT COUNT(*) AS calls,
                      COALESCE(SUM(input),0) AS input, COALESCE(SUM(output),0) AS output,
                      COALESCE(SUM(cache_read),0) AS cache_read, COALESCE(SUM(cache_write),0) AS cache_write,
                      COALESCE(SUM(reasoning),0) AS reasoning,
                      COALESCE(SUM(cost_usd),0) AS cost,
                      COALESCE(SUM(COALESCE(credits,0)),0) AS credits,
                      MIN(ts) AS start_ts, MAX(ts) AS end_ts,
                      MAX(model) AS model, MAX(project) AS project,
                      MAX(provider) AS provider,
                      COALESCE(SUM(input+output+cache_read+cache_write),0) AS tokens
               FROM usage_event WHERE client=? AND session_id=?""",
            (client, session_id),
        ).fetchone()
        if not agg or not agg["calls"]:
            return None
        models_rows = conn.execute(
            """SELECT COALESCE(model,'(未知)') AS model, COUNT(*) AS calls,
                      SUM(input+output+cache_read+cache_write) AS tokens,
                      SUM(cost_usd) AS cost, SUM(COALESCE(credits,0)) AS credits
               FROM usage_event WHERE client=? AND session_id=?
               GROUP BY model ORDER BY tokens DESC""",
            (client, session_id),
        ).fetchall()
        event_rows = conn.execute(
            """SELECT ts, client, session_id, project, model, provider,
                      input, output, cache_read, cache_write, reasoning,
                      cost_usd, cost_src, credits, latency_ms, first_token_ms,
                      status, source, precision
               FROM usage_event WHERE client=? AND session_id=?
               ORDER BY ts DESC LIMIT ?""",
            (client, session_id, limit),
        ).fetchall()
    d = dict(agg)
    d["client"] = client
    d["session_id"] = session_id
    d["title"] = meta_row["title"] if meta_row else None
    d["path"] = meta_row["path"] if meta_row else None
    d["source"] = meta_row["source"] if meta_row else None
    d["project"] = d.get("project") or (meta_row["project"] if meta_row else None)
    d["cost"] = _round(d.get("cost"))
    d["credits"] = _round(d.get("credits"), 2)
    tin = (d["input"] or 0) + (d["cache_read"] or 0) + (d["cache_write"] or 0)
    d["cache_hit"] = round((d["cache_read"] or 0) / tin, 4) if tin else 0.0
    d["models"] = [dict(r) for r in models_rows]
    d["events"] = [_event_dict(r) for r in event_rows]
    return _meta(d)


def credits() -> list[dict]:
    with db.session() as conn:
        rows = conn.execute(
            """SELECT client, session_id, ts, project, model, used, size, credits
               FROM credit_snapshot ORDER BY ts DESC"""
        ).fetchall()
    return [dict(r) for r in rows]


def sources_status(days: int = 0) -> list[dict]:
    with db.session() as conn:
        rows = conn.execute(
            """SELECT client, COUNT(*) AS files, SUM(events) AS events,
                      MAX(last_scan) AS last_scan
               FROM source_file GROUP BY client ORDER BY events DESC"""
        ).fetchall()
    return [dict(r) for r in rows]
