from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, OperationalError
from starlette.exceptions import HTTPException

from .api import attachments, auth, expenses, finance, fleet, statistics
from .config import Settings
from .db import make_engine
from .demo import DEMO_OWNER
from .models import User
from .request_limits import LimitRequestBody
from .storage import LocalStorageService


def create_app(settings: Settings | None = None):
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app):
        app.state.engine = make_engine(settings.db_path)
        try:
            if settings.environment == "production":
                with app.state.engine.connect() as connection:
                    if connection.scalar(select(User.id).where(User.username == DEMO_OWNER)) is not None:
                        raise RuntimeError("Demo database cannot run in production")
            yield
        finally:
            app.state.engine.dispose()

    app = FastAPI(title="FleetOps · 智慧车队", version="1.0.0", lifespan=lifespan)
    app.state.settings = settings
    app.state.storage = LocalStorageService(settings.upload_path)
    app.add_middleware(LimitRequestBody)
    app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins,
                       allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
                       allow_headers=["Authorization", "Content-Type", "Idempotency-Key"])
    for router in (auth.router, fleet.router, attachments.router, expenses.router, finance.router, statistics.router):
        app.include_router(router, prefix="/api/v1")

    @app.get("/api/v1/health", tags=["运维"])
    def health():
        try:
            with app.state.engine.connect() as connection:
                revision = connection.exec_driver_sql("SELECT version_num FROM alembic_version").scalar()
                if not revision:
                    raise ValueError("Missing migration")
        except (OperationalError, ValueError):
            return error(503, "database_unavailable", "数据库暂不可用，请检查迁移")
        return {"status": "ok", "database_revision": revision}

    def error(status, code, message, fields=None):
        body = {"code": code, "message": message}
        if fields:
            body["fields"] = fields
        return JSONResponse({"error": body}, status_code=status)

    @app.exception_handler(HTTPException)
    def handle_http(_request: Request, exc: HTTPException):
        detail = exc.detail
        if isinstance(detail, dict):
            return error(exc.status_code, detail["code"], detail["message"])
        return error(exc.status_code, "http_error", str(detail))

    @app.exception_handler(RequestValidationError)
    def handle_validation(_request: Request, exc: RequestValidationError):
        fields = [{"path": ".".join(map(str, e["loc"])), "message": e["msg"]} for e in exc.errors()]
        return error(422, "validation_error", "请检查表单字段", jsonable_encoder(fields))

    @app.exception_handler(IntegrityError)
    def handle_integrity(_request: Request, _exc: IntegrityError):
        return error(409, "data_conflict", "数据已存在或与当前记录冲突")

    @app.exception_handler(OperationalError)
    def handle_busy(_request: Request, _exc: OperationalError):
        return error(503, "database_unavailable", "数据库暂不可用，请稍后重试")

    return app
