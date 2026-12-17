"""HTTP security boundaries, header enforcement, and safe correlation logging."""

from __future__ import annotations

import logging
import time
import uuid

from fastapi import Request
from fastapi.responses import JSONResponse, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from .config import WebConfig
from .schemas import ErrorDetail, ErrorEnvelope


logger = logging.getLogger("kuhp_assistant.web")

MAX_MUTATION_BODY_BYTES = 16 * 1024
MUTATING_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})
DEMO_CSP = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self'; "
    "img-src 'self' data:; "
    "connect-src 'self'; "
    "object-src 'none'; "
    "base-uri 'none'; "
    "frame-ancestors 'none'"
)


def get_request_id(request: Request) -> str:
    request_id = getattr(request.state, "request_id", None)
    if not request_id:
        request_id = uuid.uuid4().hex
        request.state.request_id = request_id
    return request_id


def error_response(status_code: int, code: str, message: str, request_id: str) -> JSONResponse:
    payload = ErrorEnvelope(
        error=ErrorDetail(code=code, message=message, request_id=request_id)
    ).model_dump()
    return JSONResponse(
        status_code=status_code,
        content=payload,
        headers={"Cache-Control": "no-store"},
    )


def _apply_security_headers(response: Response, is_api: bool, dev_mode: bool) -> None:
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    if is_api:
        response.headers["Cache-Control"] = "no-store"
    elif not dev_mode:
        response.headers.setdefault("Content-Security-Policy", DEMO_CSP)


class LocalSecurityMiddleware(BaseHTTPMiddleware):
    """Enforces loopback Host, Origin/Sec-Fetch-Site, media type, body size, and safe headers."""

    def __init__(self, app, config: WebConfig):
        super().__init__(app)
        self.config = config

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        request_id = get_request_id(request)
        started = time.perf_counter()
        path = request.url.path
        is_api = path == "/api" or path.startswith("/api/")

        response = await self._enforce_boundaries(request, call_next, request_id, is_api)
        _apply_security_headers(response, is_api=is_api, dev_mode=self.config.dev_mode)

        route = request.scope.get("route")
        route_template = getattr(route, "path", None)
        if not isinstance(route_template, str):
            route_template = "/api/*" if is_api else "/static/*"

        duration_ms = round((time.perf_counter() - started) * 1000.0, 2)
        logger.info(
            "request method=%s route=%s status=%s request_id=%s duration_ms=%s",
            request.method,
            route_template,
            response.status_code,
            request_id,
            duration_ms,
        )
        return response

    async def _enforce_boundaries(
        self,
        request: Request,
        call_next: RequestResponseEndpoint,
        request_id: str,
        is_api: bool,
    ) -> Response:
        host = (request.headers.get("host") or "").strip().lower()
        if host not in self.config.allowed_hosts:
            return error_response(
                403,
                "forbidden_host",
                "Host tidak diizinkan. Buka aplikasi melalui http://127.0.0.1:8000.",
                request_id,
            )

        origin = request.headers.get("origin")
        sec_fetch_site = (request.headers.get("sec-fetch-site") or "").strip().lower()

        if is_api and request.method in MUTATING_METHODS:
            if not origin or origin.strip().lower() == "null" or origin.strip() not in self.config.allowed_origins:
                return error_response(
                    403,
                    "forbidden_origin",
                    "Origin permintaan mutasi ditolak.",
                    request_id,
                )
            if sec_fetch_site and sec_fetch_site not in {"same-origin", "same-site", "none"}:
                return error_response(
                    403,
                    "forbidden_origin",
                    "Permintaan mutasi lintas situs ditolak.",
                    request_id,
                )

            content_type = (request.headers.get("content-type") or "").split(";", 1)[0].strip().lower()
            if content_type != "application/json":
                return error_response(
                    415,
                    "unsupported_media_type",
                    "Content-Type harus application/json.",
                    request_id,
                )

            content_length = request.headers.get("content-length")
            if content_length is not None:
                try:
                    if int(content_length) > MAX_MUTATION_BODY_BYTES:
                        return error_response(
                            413,
                            "payload_too_large",
                            "Ukuran payload melebihi batas 16 KiB.",
                            request_id,
                        )
                except ValueError:
                    return error_response(422, "invalid_request", "Header Content-Length tidak valid.", request_id)

            buf = bytearray()
            async for chunk in request.stream():
                buf.extend(chunk)
                if len(buf) > MAX_MUTATION_BODY_BYTES:
                    return error_response(
                        413,
                        "payload_too_large",
                        "Ukuran payload melebihi batas 16 KiB.",
                        request_id,
                    )
            request._body = bytes(buf)
        elif is_api:
            if origin is not None:
                cleaned_origin = origin.strip()
                if cleaned_origin.lower() == "null" or cleaned_origin not in self.config.allowed_origins:
                    return error_response(
                        403,
                        "forbidden_origin",
                        "Origin permintaan API ditolak.",
                        request_id,
                    )
            if sec_fetch_site and sec_fetch_site not in {"same-origin", "same-site", "none"}:
                return error_response(
                    403,
                    "forbidden_origin",
                    "Permintaan lintas situs ditolak.",
                    request_id,
                )

        return await call_next(request)
