"""FastAPI application factory, API routes, error handlers, and safe static build serving."""

from __future__ import annotations

import logging
import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import unquote
from uuid import UUID

from fastapi import APIRouter, FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException

from kuhp_assistant.chat_engine import ChatEngine

from .config import WebConfig
from .repository import (
    ConversationBusyError,
    ConversationNotFoundError,
    ConversationRepository,
    InferenceBusyError,
    InvalidCursorError,
    RequestConflictError,
    TurnNotFoundError,
)
from .schemas import (
    ComponentStatus,
    ConversationDetailDTO,
    ConversationListDTO,
    ConversationSummaryDTO,
    CreateConversationRequest,
    CreateTurnRequest,
    HealthDTO,
    Mode,
    TurnDTO,
)
from .security import LocalSecurityMiddleware, error_response, get_request_id
from .service import (
    ConversationService,
    DatabaseNotReadyError,
    HealthService,
    ModeUnavailableError,
    build_chat_processor,
)
from .worker import TurnProcessor, TurnWorker


logger = logging.getLogger("kuhp_assistant.web.app")

MISSING_BUILD_HTML = (
    "<!doctype html><html lang='id'><head><meta charset='utf-8'>"
    "<title>Asisten KUHP — Build belum tersedia</title></head>"
    "<body><h1>Build frontend belum tersedia</h1>"
    "<p>Jalankan <code>npm run build</code> pada direktori <code>web/</code> "
    "untuk menyiapkan aset demo.</p></body></html>"
)


def _resolve_dist_asset(dist_dir: Path, raw_path: str) -> Path | None:
    """Resolve a URL path strictly inside web/dist without traversing out or exposing dotfiles."""
    decoded = raw_path
    for _ in range(3):
        next_decoded = unquote(decoded)
        if next_decoded == decoded:
            break
        decoded = next_decoded
    if "\x00" in decoded or "\\" in decoded or ":" in decoded or "%" in decoded:
        return None
    parts = [part for part in decoded.split("/") if part]
    if any(part in {".", ".."} or part.startswith(".") for part in parts):
        return None
    base = dist_dir.resolve()
    if not base.is_dir():
        return None
    target = (base.joinpath(*parts) if parts else base / "index.html").resolve()
    if not target.is_relative_to(base) or not target.is_file():
        return None
    return target


def create_app(
    config: WebConfig | None = None,
    *,
    chat_engine: ChatEngine | None = None,
    turn_processor: TurnProcessor | None = None,
    retrieval_status: ComponentStatus = "disabled",
    model_status: ComponentStatus | None = None,
    available_modes: tuple[Mode, ...] = (),
    snapshot_date: str | None = None,
) -> FastAPI:
    """Create the FastAPI application; optional runtime dependencies exist only for DI testing."""
    cfg = config or WebConfig()
    repository = ConversationRepository(cfg.db_path)

    effective_processor = turn_processor
    effective_retrieval = retrieval_status
    effective_model = model_status
    effective_modes = available_modes
    effective_snapshot_date = snapshot_date

    if chat_engine is not None:
        effective_processor = build_chat_processor(repository, chat_engine)
        effective_retrieval = "ready"
        effective_snapshot_date = chat_engine.corpus.snapshot_date
        if not effective_modes:
            if chat_engine.generator is None:
                effective_modes = ("source_only",)
                effective_model = "disabled"
            elif getattr(chat_engine.generator, "has_adapter", False):
                effective_modes = ("base", "finetuned", "source_only")
                effective_model = "ready"
            else:
                effective_modes = ("base", "source_only")
                effective_model = "ready"

    health_service = HealthService(
        cfg,
        retrieval_status=effective_retrieval,
        model_status=effective_model,
        available_modes=effective_modes,
        snapshot_date=effective_snapshot_date,
    )
    worker = TurnWorker(
        repository=repository,
        processor=effective_processor,
        timeout_seconds=cfg.turn_timeout_seconds,
        on_storage_error=health_service.set_database_error,
    )
    conversation_service = ConversationService(repository, health_service, worker, config=cfg)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.config = cfg
        app.state.health_service = health_service
        app.state.repository = repository
        app.state.worker = worker
        app.state.conversation_service = conversation_service
        conversation_service.startup()
        try:
            yield
        finally:
            conversation_service.shutdown_loader(timeout=10.0)
            worker.shutdown(grace_seconds=cfg.shutdown_grace_seconds)

    app = FastAPI(
        title="Asisten Hukum KUHP Lokal API",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/api/docs" if cfg.dev_mode else None,
        redoc_url=None,
        openapi_url="/api/openapi.json" if cfg.dev_mode else None,
    )
    app.add_middleware(LocalSecurityMiddleware, config=cfg)

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(request: Request, exc: StarletteHTTPException) -> Response:
        request_id = get_request_id(request)
        if request.url.path == "/api" or request.url.path.startswith("/api/"):
            code = "not_found" if exc.status_code == 404 else "http_error"
            detail = exc.detail if isinstance(exc.detail, str) else "Permintaan ditolak."
            return error_response(exc.status_code, code, detail, request_id)
        return JSONResponse(status_code=exc.status_code, content={"detail": "Not found"})

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, _exc: RequestValidationError) -> Response:
        request_id = get_request_id(request)
        return error_response(422, "invalid_request", "Payload atau parameter permintaan tidak valid.", request_id)

    @app.exception_handler(InvalidCursorError)
    async def handle_invalid_cursor(request: Request, exc: InvalidCursorError) -> Response:
        return error_response(422, "invalid_cursor", str(exc), get_request_id(request))

    @app.exception_handler(ConversationNotFoundError)
    async def handle_conversation_not_found(request: Request, exc: ConversationNotFoundError) -> Response:
        return error_response(404, "not_found", str(exc), get_request_id(request))

    @app.exception_handler(TurnNotFoundError)
    async def handle_turn_not_found(request: Request, exc: TurnNotFoundError) -> Response:
        return error_response(404, "not_found", str(exc), get_request_id(request))

    @app.exception_handler(ConversationBusyError)
    async def handle_conversation_busy(request: Request, exc: ConversationBusyError) -> Response:
        return error_response(409, "conversation_busy", str(exc), get_request_id(request))

    @app.exception_handler(InferenceBusyError)
    async def handle_inference_busy(request: Request, exc: InferenceBusyError) -> Response:
        return error_response(409, "inference_busy", str(exc), get_request_id(request))

    @app.exception_handler(RequestConflictError)
    async def handle_request_conflict(request: Request, exc: RequestConflictError) -> Response:
        return error_response(409, "request_conflict", str(exc), get_request_id(request))

    @app.exception_handler(ModeUnavailableError)
    async def handle_mode_unavailable(request: Request, exc: ModeUnavailableError) -> Response:
        return error_response(503, exc.code, str(exc), get_request_id(request))

    @app.exception_handler(DatabaseNotReadyError)
    async def handle_db_not_ready(request: Request, exc: DatabaseNotReadyError) -> Response:
        return error_response(503, "service_not_ready", str(exc), get_request_id(request))

    @app.exception_handler(sqlite3.Error)
    async def handle_sqlite_error(request: Request, exc: sqlite3.Error) -> Response:
        request_id = get_request_id(request)
        logger.error("sqlite_operation_failed request_id=%s exc_type=%s", request_id, type(exc).__name__)
        return error_response(500, "internal_error", "Terjadi kesalahan penyimpanan internal.", request_id)

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> Response:
        request_id = get_request_id(request)
        logger.error("unhandled_error request_id=%s exc_type=%s", request_id, type(exc).__name__)
        return error_response(500, "internal_error", "Terjadi kesalahan internal server.", request_id)

    api_v1 = APIRouter(prefix="/api/v1")

    @api_v1.get("/health", response_model=HealthDTO)
    async def get_health() -> HealthDTO:
        return health_service.get_health()

    @api_v1.get("/conversations", response_model=ConversationListDTO)
    def list_conversations(
        limit: int = Query(default=30, ge=1, le=100),
        cursor: str | None = Query(default=None),
    ) -> ConversationListDTO:
        return conversation_service.list_conversations(limit=limit, cursor=cursor)

    @api_v1.post("/conversations", response_model=ConversationSummaryDTO)
    def create_conversation(payload: CreateConversationRequest) -> Response:
        summary, created = conversation_service.create_conversation(str(payload.client_request_id))
        return JSONResponse(
            status_code=201 if created else 200,
            content=summary.model_dump(),
        )

    @api_v1.get("/conversations/{conversation_id}", response_model=ConversationDetailDTO)
    def get_conversation(conversation_id: UUID) -> ConversationDetailDTO:
        return conversation_service.get_conversation_detail(str(conversation_id))

    @api_v1.delete("/conversations/{conversation_id}", status_code=204)
    async def delete_conversation(request: Request, conversation_id: UUID) -> Response:
        body = await request.body()
        if body:
            return error_response(
                422,
                "invalid_request",
                "Body permintaan DELETE harus kosong.",
                get_request_id(request),
            )
        conversation_service.delete_conversation(str(conversation_id))
        return Response(status_code=204)

    @api_v1.post("/conversations/{conversation_id}/turns", response_model=TurnDTO)
    def create_turn(conversation_id: UUID, payload: CreateTurnRequest) -> Response:
        turn_dto, created = conversation_service.submit_turn(
            conversation_id=str(conversation_id),
            client_request_id=str(payload.client_request_id),
            content=payload.content,
            mode=payload.mode,
        )
        if created or turn_dto.state == "pending":
            status_code = 202
        else:
            status_code = 200
        return JSONResponse(status_code=status_code, content=turn_dto.model_dump())

    @api_v1.get("/turns/{turn_id}", response_model=TurnDTO)
    def get_turn(turn_id: UUID) -> TurnDTO:
        return conversation_service.get_turn(str(turn_id))

    app.include_router(api_v1)

    @app.api_route("/api", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"])
    @app.api_route("/api/{rest:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"])
    async def api_not_found(request: Request, rest: str = "") -> JSONResponse:
        del rest
        return error_response(404, "not_found", "Endpoint API tidak ditemukan.", get_request_id(request))

    @app.get("/")
    async def serve_index() -> Response:
        index_file = _resolve_dist_asset(cfg.dist_dir, "")
        if index_file is None:
            return HTMLResponse(content=MISSING_BUILD_HTML, status_code=503)
        return FileResponse(index_file, media_type="text/html; charset=utf-8")

    @app.get("/{asset_path:path}")
    async def serve_static_asset(request: Request, asset_path: str) -> Response:
        if asset_path == "api" or asset_path.startswith("api/"):
            return error_response(404, "not_found", "Endpoint API tidak ditemukan.", get_request_id(request))
        target = _resolve_dist_asset(cfg.dist_dir, asset_path)
        if target is None:
            return Response(status_code=404, content="Aset tidak ditemukan.")
        return FileResponse(target)

    return app
