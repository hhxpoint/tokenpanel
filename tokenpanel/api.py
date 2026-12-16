"""本地只读 API 的统一实现（FastAPI 与标准库服务共用）。"""

from __future__ import annotations

import json
import sys
from urllib.parse import quote

from . import (
    __version__,
    agents,
    analytics,
    catalog,
    config,
    db,
    diagnostics,
    discovery,
    doctor,
    exporter,
    feeds,
    fx,
    ingest,
    logsetup,
    pricing,
    registry,
    runtime,
    updater,
)

JSON = "application/json; charset=utf-8"
STATIC_FILES = {
    "index.html": "text/html; charset=utf-8",
    "app.css": "text/css; charset=utf-8",
    "app.js": "application/javascript; charset=utf-8",
    "icon.png": "image/png",
}


def _json_bytes(data) -> bytes:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def _int(q: dict, name: str, default: int) -> int:
    try:
        return int(q.get(name, [default])[0])
    except (TypeError, ValueError):
        return default


def _str(q: dict, name: str, default: str = "") -> str:
    return str(q.get(name, [default])[0])


def _bool(q: dict, name: str) -> bool:
    return str(q.get(name, ["false"])[0]).lower() in ("1", "true", "yes", "on")


def _serve_static(name: str) -> tuple[int, str, bytes] | None:
    if name not in STATIC_FILES:
        return None
    target = config.WEB_DIR / name
    try:
        return 200, STATIC_FILES[name], target.read_bytes()
    except OSError:
        return None


def _blogs_payload() -> dict:
    data = feeds.load_cache()
    return {
        "fetched_at": data.get("fetched_at", 0),
        "feeds": data.get("feeds", []),
        "posts": data.get("posts", []),
        "count": len(data.get("posts", [])),
        "stats": data.get("stats", {}),
        "ttl": feeds.TTL_SEC,
    }


def _health(lite: bool = False) -> dict:
    data_state = runtime.data_status()
    if lite:
        return {
            "events": 0,
            "version": __version__,
            "scan": runtime.scan_status(),
            **data_state,
        }
    with db.session() as conn:
        last = conn.execute(
            "SELECT client, MAX(last_scan) AS ts, SUM(events) AS events, COUNT(*) AS files "
            "FROM source_file GROUP BY client"
        ).fetchall()
        errs = conn.execute(
            "SELECT ts, client, errors FROM scan_log WHERE errors != '' ORDER BY ts DESC LIMIT 10"
        ).fetchall()
        unpriced = pricing.unpriced_models(conn)
        unnamed = pricing.unnamed_stats(conn)
        total = conn.execute("SELECT COUNT(*) AS n FROM usage_event").fetchone()["n"]
    return {
        "events": total,
        "sources": [dict(r) for r in last],
        "recent_errors": [dict(r) for r in errs],
        "unpriced_models": unpriced[:60],
        "unnamed": unnamed,
        "version": __version__,
        "deps": doctor.dependency_status(),
        "scan": runtime.scan_status(),
        "config": {"db": str(config.DB_PATH), "pricing": str(config.PRICING_PATH)},
        **data_state,
    }


def handle_get(path: str, q: dict) -> tuple[int, str, bytes]:
    if path in ("/", "/index.html"):
        static = _serve_static("index.html")
        return static or (404, JSON, _json_bytes({"error": "web assets missing"}))
    if path.startswith("/") and "." in path.rsplit("/", 1)[-1]:
        static = _serve_static(path.lstrip("/"))
        if static:
            return static

    days = _int(q, "days", 30)
    client = _str(q, "client")

    def ok(data: object) -> tuple[int, str, bytes]:
        return 200, JSON, _json_bytes(data)

    if path == "/api/meta":
        return ok({
            "version": __version__,
            "clients": registry.all_clients(),
            "platform": sys.platform,
            "home": str(config.HOME),
        })
    if path == "/api/overview":
        return ok(analytics.overview(_int(q, "days", 7), client))
    if path == "/api/trend":
        return ok(analytics.trend(days, client, _str(q, "metric", "tokens")))
    if path == "/api/heatmap":
        return ok(analytics.heatmap(_int(q, "days", 365), client, _str(q, "metric", "tokens")))
    if path == "/api/models":
        return ok(analytics.models(days, client, _str(q, "q"), _str(q, "sort", "tokens"), _str(q, "order", "desc")))
    if path == "/api/providers":
        return ok(analytics.providers(days, client, _str(q, "q"), _str(q, "sort", "tokens"), _str(q, "order", "desc")))
    if path == "/api/requests":
        return ok(analytics.requests(
            days, client, _str(q, "model"), _str(q, "provider"), _str(q, "status"),
            _str(q, "q"), _str(q, "sort", "ts"), _str(q, "order", "desc"),
            _int(q, "limit", 50), _int(q, "offset", 0),
        ))
    if path == "/api/projects":
        return ok(analytics.projects(days, client))
    if path == "/api/sessions":
        return ok(analytics.sessions(days, client, _str(q, "q"), _int(q, "limit", 60)))
    if path == "/api/session":
        cid, sid = _str(q, "client"), _str(q, "id")
        detail = analytics.session_detail(cid, sid, _int(q, "limit", 300))
        if detail is None:
            return 404, JSON, _json_bytes({"error": "session not found"})
        if _bool(q, "transcript"):
            detail["transcript"] = agents.session_transcript(cid, sid, _int(q, "tlimit", 240))
        return ok(detail)
    if path == "/api/transcript":
        return ok(agents.session_transcript(_str(q, "client"), _str(q, "id"), _int(q, "limit", 240)))
    if path == "/api/credits":
        return ok(analytics.credits())
    if path == "/api/discovery":
        return ok(discovery.report())
    if path == "/api/agents":
        return ok(agents.agents_overview())
    if path == "/api/skills":
        data = agents.scan_skills()
        c = client
        if c:
            data["items"] = [it for it in data["items"] if c in it["clients"]]
            data["count"] = len(data["items"])
        return ok(data)
    if path == "/api/skill":
        skill = agents.skill_content(_str(q, "path"))
        if skill is None:
            return 404, JSON, _json_bytes({"error": "skill not found"})
        return ok(skill)
    if path == "/api/mcp":
        data = agents.scan_mcp()
        c = client
        if c:
            data["items"] = [it for it in data["items"] if c in it["clients"]]
            data["count"] = len(data["items"])
        return ok(data)
    if path == "/api/plugins":
        data = agents.scan_plugins()
        c = client
        if c:
            data["items"] = [it for it in data["items"] if c in it["clients"]]
            data["count"] = len(data["items"])
        return ok(data)
    if path == "/api/prompts":
        data = agents.scan_prompts()
        c = client
        if c:
            data["items"] = [it for it in data["items"] if it["client"] == c]
            data["count"] = len(data["items"])
        return ok(data)
    if path == "/api/prompt":
        prompt = agents.prompt_content(_str(q, "path"))
        if prompt is None:
            return 404, JSON, _json_bytes({"error": "prompt not found"})
        return ok(prompt)
    if path == "/api/fx":
        return ok(fx.get(force=_bool(q, "refresh")))
    if path == "/api/credits-pricing":
        return ok(pricing.all_credit_pricing())
    if path == "/api/catalog":
        return ok(catalog.load())
    if path == "/api/blogs":
        return ok(_blogs_payload())
    if path == "/api/health":
        return ok(_health(lite=_bool(q, "lite")))
    if path == "/api/version":
        return ok(updater.version_info())
    if path == "/api/update":
        return ok(updater.check())
    if path == "/api/diagnostics":
        return (
            200,
            "application/zip",
            diagnostics.build_zip(),
        )
    if path == "/api/export":
        try:
            body = exporter.export_csv(days, client)
        except ValueError as exc:
            return 400, JSON, _json_bytes({"error": str(exc)})
        return 200, "text/csv; charset=utf-8", body
    return 404, JSON, _json_bytes({"error": "not found"})


def handle_post(path: str, q: dict) -> tuple[int, str, bytes]:
    def ok(data: object) -> tuple[int, str, bytes]:
        return 200, JSON, _json_bytes(data)

    if path == "/api/blogs/refresh":
        try:
            data = feeds.refresh(force=True)
        except Exception as exc:
            logsetup.capture(exc, f"POST {path}")
            return 500, JSON, _json_bytes({"error": str(exc)})
        return ok({
            "fetched_at": data.get("fetched_at", 0),
            "feeds": data.get("feeds", []),
            "posts": data.get("posts", []),
            "count": len(data.get("posts", [])),
            "stats": data.get("stats", {}),
            "ttl": feeds.TTL_SEC,
        })
    if path == "/api/credits-plan":
        client = _str(q, "client")
        plan = _str(q, "plan")
        custom_raw = _str(q, "custom")
        custom = None
        if custom_raw:
            try:
                custom = float(custom_raw)
            except ValueError:
                return 400, JSON, _json_bytes({"error": "自定义单价必须是数字"})
        try:
            info = pricing.set_credit_plan(client, plan, custom)
        except ValueError as exc:
            return 400, JSON, _json_bytes({"error": str(exc)})
        runtime.data_updated()
        return ok({"ok": True, "info": info, "pricing": pricing.all_credit_pricing()})
    if path == "/api/heartbeat":
        runtime.beat()
        return ok({"ok": True})
    if path == "/api/scan":
        force = _bool(q, "force")
        try:
            runtime.scan_started()
            result = ingest.run(force=force)
            added = sum(v.get("added", 0) for v in result.get("sources", {}).values())
            runtime.scan_finished(added)
            return ok(result)
        except Exception as exc:
            runtime.scan_finished(0, str(exc))
            return 500, JSON, _json_bytes({"error": str(exc)})
    return 404, JSON, _json_bytes({"error": "not found"})


def attachment_headers(name: str) -> dict:
    return {"Content-Disposition": f"attachment; filename=\"{quote(name)}\""}
