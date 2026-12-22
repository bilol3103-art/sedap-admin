"""Sedap HTTP server entry point wiring REST API routes and static frontend."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
from typing import Any, Dict
from urllib.parse import urlsplit

from server.config import Config, load_config
from server.db import connect_db, init_db
from server.modules import auth, customers, dashboard, foods, orders, reviews, wallet
from server.router import Router
from server.shared.errors import AppError
from server.shared.http_utils import RequestContext, Response, parse_query_string

mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("text/css", ".css")
mimetypes.add_type("image/svg+xml", ".svg")


def build_router() -> Router:
    router = Router()

    def health_handler(ctx: RequestContext) -> Response:
        return Response(200, {"status": "ok", "service": "sedap-admin"})

    router.add("GET", "/api/health", health_handler)
    auth.register_routes(router)
    dashboard.register_routes(router)
    foods.register_routes(router)
    customers.register_routes(router)
    orders.register_routes(router)
    reviews.register_routes(router)
    wallet.register_routes(router)
    return router


def dispatch_api_request(
    config: Config,
    router: Router,
    method: str,
    path: str,
    raw_query: str = "",
    headers: Dict[str, str] = None,
    body: Dict[str, Any] = None,
) -> Response:
    """Execute an API request against router + SQLite without requiring a socket."""
    conn = connect_db(config.db_path)
    try:
        handler, params = router.match(method, path)
        headers_lower = {k.lower(): v for k, v in (headers or {}).items()}
        ctx = RequestContext(
            method=method,
            path=path,
            query=parse_query_string(raw_query),
            headers=headers_lower,
            body=body or {},
            params=params,
            conn=conn,
            config=config,
        )
        ctx.user = auth.load_session_user(conn, ctx.session_token())
        return handler(ctx)
    except AppError as exc:
        return Response(exc.status_code, {"error": exc.message, "fields": exc.fields})
    except Exception as exc:
        return Response(500, {"error": f"Ichki server xatosi: {exc}", "fields": {}})
    finally:
        conn.close()


def make_handler_class(config: Config, router: Router):
    class SedapHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def do_GET(self) -> None:
            self._handle_request("GET")

        def do_POST(self) -> None:
            self._handle_request("POST")

        def do_PATCH(self) -> None:
            self._handle_request("PATCH")

        def do_DELETE(self) -> None:
            self._handle_request("DELETE")

        def _handle_request(self, method: str) -> None:
            parsed = urlsplit(self.path)
            path = parsed.path

            if path.startswith("/api/"):
                self._handle_api(method, path, parsed.query)
                return

            if method != "GET":
                self._send_json(405, {"error": "Metod qo‘llab-quvvatlanmaydi", "fields": {}})
                return

            self._serve_static(path)

        def _read_json_body(self) -> Dict[str, Any]:
            content_len_raw = self.headers.get("Content-Length", "0")
            try:
                content_len = int(content_len_raw)
            except ValueError:
                raise AppError(400, "Noto‘g‘ri Content-Length")

            if content_len == 0:
                return {}
            if content_len > 2 * 1024 * 1024:
                raise AppError(413, "So‘rov hajmi juda katta")

            raw = self.rfile.read(content_len)
            try:
                parsed = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                raise AppError(400, "JSON formati noto‘g‘ri")

            if not isinstance(parsed, dict):
                raise AppError(400, "JSON obyekt bo‘lishi kerak")
            return parsed

        def _handle_api(self, method: str, path: str, raw_query: str) -> None:
            try:
                body = self._read_json_body() if method in ("POST", "PATCH", "PUT") else {}
            except AppError as exc:
                self._send_json(exc.status_code, {"error": exc.message, "fields": exc.fields})
                return
            response = dispatch_api_request(
                config=config,
                router=router,
                method=method,
                path=path,
                raw_query=raw_query,
                headers=dict(self.headers.items()),
                body=body,
            )
            self._send_json(response.status, response.payload, response.headers)

        def _serve_static(self, req_path: str) -> None:
            static_root = config.static_dir.resolve()
            rel = "index.html" if req_path in ("", "/") else req_path.lstrip("/")
            candidate = (static_root / rel).resolve()

            # Block directory traversal
            if static_root not in candidate.parents and candidate != static_root:
                self._send_json(403, {"error": "Ruxsat etilmagan yo‘l", "fields": {}})
                return

            if not candidate.exists() or not candidate.is_file():
                # SPA fallback for non-asset paths
                if "." not in Path(rel).name:
                    candidate = static_root / "index.html"
                else:
                    self._send_json(404, {"error": "Fayl topilmadi", "fields": {}})
                    return

            content_type, _ = mimetypes.guess_type(str(candidate))
            data = candidate.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", f"{content_type or 'application/octet-stream'}; charset=utf-8"
                             if (content_type or "").startswith(("text/", "application/javascript", "application/json"))
                             else (content_type or "application/octet-stream"))
            self.send_header("Content-Length", str(len(data)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store" if candidate.name == "index.html" else "public, max-age=300")
            self.end_headers()
            self.wfile.write(data)

        def _send_json(self, status: int, payload: Dict[str, Any], extra_headers: Dict[str, str] = None) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("X-Content-Type-Options", "nosniff")
            if extra_headers:
                for key, value in extra_headers.items():
                    self.send_header(key, value)
            self.end_headers()
            self.wfile.write(raw)

    return SedapHandler


def create_server(config: Config) -> ThreadingHTTPServer:
    init_db(config.db_path, seed_demo=config.seed_demo)
    router = build_router()
    return ThreadingHTTPServer((config.host, config.port), make_handler_class(config, router))


def main() -> None:
    config = load_config()
    server = create_server(config)
    print(f"Sedap server ishga tushdi: http://{config.host}:{config.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer to‘xtatilmoqda...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
