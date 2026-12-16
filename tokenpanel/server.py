"""本地 API 服务（FastAPI 版本，可选安装）。只读本地 SQLite，不向外发任何请求。

接口实现全部在 api.py，本文件只做路由适配；没装 FastAPI 时自动退回 server_fallback。
"""

from __future__ import annotations

import json
import time
from urllib.parse import parse_qs

from fastapi import FastAPI, Request
from fastapi.responses import Response

from . import api, diagnostics, logsetup

app = FastAPI(title="TokenPanel", docs_url=None, redoc_url=None)


def _extra_headers(path: str) -> dict:
    stamp = time.strftime("%Y%m%d-%H%M")
    if path == "/api/diagnostics":
        return {"Content-Disposition": f'attachment; filename="{diagnostics.default_name()}"'}
    if path == "/api/export":
        return {"Content-Disposition": f'attachment; filename="tokenpanel-{stamp}.csv"'}
    return {}


@app.api_route("/{full_path:path}", methods=["GET", "POST"])
async def dispatch(full_path: str, request: Request) -> Response:
    path = "/" + full_path
    q = parse_qs(request.url.query)
    try:
        if request.method == "POST":
            code, ctype, body = api.handle_post(path, q)
        else:
            code, ctype, body = api.handle_get(path, q)
    except Exception as exc:  # 任何未单独捕获的异常都留下堆栈，同时保持接口返回结构一致
        logsetup.capture(exc, f"{request.method} {path}")
        code, ctype, body = 500, api.JSON, json.dumps({"error": str(exc)}, ensure_ascii=False).encode("utf-8")
    headers = _extra_headers(path)
    if path == "/api/diagnostics":
        headers["Content-Type"] = "application/zip"
        return Response(content=body, status_code=code, media_type="application/zip", headers=headers)
    if path == "/api/export":
        headers["Content-Type"] = "text/csv; charset=utf-8"
        return Response(content=body, status_code=code, media_type="text/csv; charset=utf-8", headers=headers)
    if ctype.startswith("application/json"):
        return Response(content=body, status_code=code, media_type="application/json",
                        headers={"Cache-Control": "no-store"})
    return Response(content=body, status_code=code, media_type=ctype,
                    headers={"Cache-Control": "no-store"})
