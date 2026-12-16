"""CSV 导出（两种服务实现共用）。"""

from __future__ import annotations

import csv
import io
from datetime import datetime

from . import db, registry

COLUMNS = [
    "时间", "客户端", "会话", "项目", "模型", "供应商",
    "输入", "输出", "缓存读", "缓存写", "推理", "成本USD",
    "积分", "耗时ms", "首字ms", "状态", "来源",
]


def since_ms(days: int) -> int:
    import time

    return 0 if days <= 0 else int((time.time() - days * 86400) * 1000)


MAX_ROWS = 200_000


def export_csv(days: int = 30, client: str = "", max_rows: int = MAX_ROWS) -> bytes:
    """UTF-8 BOM 保证 Excel 双击打开不乱码。

    超过 max_rows 直接报错而不是悄悄截断——导出半个报表比报错更糟。
    """
    where = "ts >= ?"
    params: list = [since_ms(days)]
    if client:
        where += " AND client = ?"
        params.append(registry.canonical(client))
    with db.session() as conn:
        rows = conn.execute(
            f"""SELECT ts, client, session_id, project, model, provider,
                      input, output, cache_read, cache_write, reasoning, cost_usd,
                      credits, latency_ms, first_token_ms, status, source
               FROM usage_event WHERE {where} ORDER BY ts LIMIT ?""",
            [*params, max_rows + 1],
        ).fetchall()
    if len(rows) > max_rows:
        raise ValueError(f"记录超过 {max_rows:,} 条，请缩小时间范围后再导出")

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(COLUMNS)
    for r in rows:
        writer.writerow([
            datetime.fromtimestamp((r["ts"] or 0) / 1000).strftime("%Y-%m-%d %H:%M:%S"),
            r["client"], r["session_id"], r["project"] or "", r["model"] or "",
            r["provider"] or "",
            r["input"], r["output"], r["cache_read"], r["cache_write"],
            r["reasoning"],
            "" if r["cost_usd"] is None else round(r["cost_usd"], 6),
            "" if r["credits"] is None else round(r["credits"], 4),
            "" if r["latency_ms"] is None else r["latency_ms"],
            "" if r["first_token_ms"] is None else r["first_token_ms"],
            r["status"] or "ok",
            r["source"] or "",
        ])
    return buf.getvalue().encode("utf-8-sig")
