"""零依赖降级服务（Python 标准库）。

FastAPI 装不上或未安装时自动使用这一套，接口与 server.py 完全一致。
本地单人使用，ThreadingHTTPServer 足够。真正逻辑在 api.py。
"""

from __future__ import annotations

import json
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from . import api, diagnostics, logsetup, runtime


class Handler(BaseHTTPRequestHandler):
    server_version = "TokenPanel"

    def log_message(self, fmt, *args):  # 静默默认访问日志
        pass

    def _send(self, code: int, body: bytes, ctype: str = api.JSON, extra: dict | None = None) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def _extra_headers(self, path: str) -> dict:
        stamp = time.strftime("%Y%m%d-%H%M")
        if path == "/api/diagnostics":
            return {"Content-Disposition": f'attachment; filename="{diagnostics.default_name()}"'}
        if path == "/api/export":
            return {"Content-Disposition": f'attachment; filename="tokenpanel-{stamp}.csv"'}
        return {}

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        q = parse_qs(parsed.query)
        try:
            code, ctype, body = api.handle_get(parsed.path, q)
        except Exception as exc:  # 服务不因单请求异常退出
            logsetup.capture(exc, f"GET {self.path}")
            code, ctype, body = 500, api.JSON, json.dumps({"error": str(exc)}, ensure_ascii=False).encode("utf-8")
        self._send(code, body, ctype, self._extra_headers(parsed.path))

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        q = parse_qs(parsed.query)
        length = int(self.headers.get("Content-Length") or 0)
        if length:
            try:
                self.rfile.read(min(length, 1_048_576))
            except OSError:
                pass
        try:
            code, ctype, body = api.handle_post(parsed.path, q)
        except Exception as exc:
            logsetup.capture(exc, f"POST {self.path}")
            code, ctype, body = 500, api.JSON, json.dumps({"error": str(exc)}, ensure_ascii=False).encode("utf-8")
        self._send(code, body, ctype)


def _watchdog() -> None:
    """desktop 模式下：页面关闭、心跳停止后自动退出进程。"""
    import os

    deadline = time.time() + 45
    while not runtime.BEAT["seen"] and time.time() < deadline:
        time.sleep(1)
    while True:
        time.sleep(3)
        if runtime.should_exit():
            os._exit(0)


def serve(port: int = 8765, watch: bool = False, quiet: bool = False) -> None:
    import threading

    try:
        httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    except OSError as exc:
        if not quiet:
            print(f"端口 {port} 无法绑定：{exc}")
            print(f"可能已有实例在运行；如需换端口：python -m tokenpanel serve --port {port + 1}")
        raise SystemExit(1) from None
    if watch:
        threading.Thread(target=_watchdog, daemon=True).start()
    if not quiet:
        suffix = " · 窗口关闭后自动退出" if watch else ""
        print(f"面板地址: http://127.0.0.1:{port}  (标准库模式{suffix})")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
