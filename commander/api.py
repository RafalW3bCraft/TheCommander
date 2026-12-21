from contextlib import asynccontextmanager
from pathlib import Path
from uuid import UUID

import psycopg
from fastapi import Depends, FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from commander import auth, memory
from commander.contracts import (
    AuthStatusView,
    Bootstrap,
    ErrorResponse,
    Login,
    MemoryEdit,
    MemoryIndexStatusView,
    MemoryInput,
    MemorySearchView,
    MemoryView,
    Reauthentication,
    SessionView,
    StatusView,
    UserView,
)
from commander.db import Database
from commander.errors import DomainError
from commander.settings import Settings


def create_app(settings=None, transport=None):
    settings = settings or Settings()
    db = Database(settings)

    @asynccontextmanager
    async def lifespan(app):
        db.migrate()
        yield

    app = FastAPI(
        title="TheCommander",
        version="0.2.0",
        lifespan=lifespan,
        responses={
            code: {"model": ErrorResponse}
            for code in (400, 401, 403, 404, 409, 413, 422, 429, 502, 503)
        },
    )
    app.state.db = db
    app.state.settings = settings
    app.state.transport = transport

    @app.exception_handler(DomainError)
    async def domain_error(request, exc):
        return JSONResponse(
            {"error": {"code": exc.code, "message": exc.message}}, status_code=exc.status
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        # Pydantic input fields can contain passwords and tokens. Never echo them.
        return JSONResponse(
            {
                "error": {
                    "code": "validation",
                    "message": "Check the submitted fields",
                    "fields": [
                        {"field": ".".join(map(str, e["loc"])), "message": e["msg"]}
                        for e in exc.errors()
                    ],
                }
            },
            status_code=422,
        )

    @app.exception_handler(psycopg.errors.UniqueViolation)
    async def conflict(request, exc):
        return JSONResponse(
            {"error": {"code": "conflict", "message": "This record already exists"}},
            status_code=409,
        )

    @app.exception_handler(psycopg.errors.ForeignKeyViolation)
    async def referenced(request, exc):
        return JSONResponse(
            {
                "error": {
                    "code": "conflict",
                    "message": "This record is still referenced by retained data",
                }
            },
            status_code=409,
        )

    @app.exception_handler(Exception)
    async def unexpected(request, exc):
        return JSONResponse(
            {
                "error": {
                    "code": "unavailable",
                    "message": "Service unavailable. Check the server and database health.",
                }
            },
            status_code=503,
        )

    @app.middleware("http")
    async def boundaries(request, call_next):
        origin = request.headers.get("origin")
        if (
            request.method not in ("GET", "HEAD", "OPTIONS")
            and origin
            and origin != settings.app_origin
        ):
            return JSONResponse(
                {"error": {"code": "origin", "message": "Origin not allowed"}}, status_code=403
            )
        # The document upload route enforces its own bounded multipart size and
        # streams directly to FastAPI; all other JSON requests retain the 64 KiB cap.
        if not (request.method == "POST" and request.url.path == "/api/documents"):
            body = bytearray()
            async for chunk in request.stream():
                body.extend(chunk)
                if len(body) > 65536:
                    return JSONResponse(
                        {"error": {"code": "too_large", "message": "Request too large"}},
                        status_code=413,
                    )
            request._body = bytes(body)
        response = await call_next(request)
        response.headers.update(
            {
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
                "Content-Security-Policy": "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
            }
        )
        if settings.production:
            response.headers["Strict-Transport-Security"] = "max-age=31536000"
        return response

    def principal(request: Request):
        row = auth.authenticate(db, request)
        auth.throttle(db, "api:" + str(row["owner_id"]), settings.api_rate_limit_per_minute)
        return row["owner_id"]

    def set_session_cookie(response, token):
        response.set_cookie(
            "commander_session",
            token,
            httponly=True,
            secure=settings.production,
            samesite="strict",
            max_age=43200,
            path="/",
        )

    def logged_in(response, owner):
        token, result = auth.session(db, owner)
        set_session_cookie(response, token)
        return result

    from commander import accounts

    accounts.register_routes(app, db, settings, principal, logged_in, set_session_cookie)

    from fastapi import Response

    @app.get("/health/live", response_model=StatusView)
    def health_live():
        return {"status": "alive"}

    @app.get("/health/ready", response_model=StatusView)
    def health_ready():
        db.one("SELECT 1")
        if settings.sandbox_enabled and not db.one(
            "SELECT 1 FROM sandbox_heartbeats WHERE id='runner' AND seen_at>now()-interval '30 seconds'"
        ):
            raise DomainError("Sandbox runner is offline", 503, "worker_unavailable")
        return {"status": "ready"}

    @app.get("/health/worker", response_model=StatusView)
    def health_worker():
        row = db.one(
            "SELECT bool_or(seen_at>now()-interval '30 seconds') AS online FROM worker_heartbeats"
        )
        if not row["online"]:
            raise DomainError("Worker is offline", 503, "worker_unavailable")
        return {"status": "ready"}

    @app.get("/api/auth/status", response_model=AuthStatusView)
    def auth_status():
        return {"bootstrap_required": not bool(db.one("SELECT 1 FROM owners LIMIT 1"))}

    @app.post("/api/auth/bootstrap", response_model=UserView)
    def bootstrap(data: Bootstrap, request: Request, response: Response):
        auth.throttle(db, "login:" + (request.client.host if request.client else "unknown"))
        owner = auth.bootstrap(db, settings, data)
        return logged_in(response, owner)

    @app.post("/api/auth/login", response_model=UserView)
    def login(data: Login, request: Request, response: Response):
        auth.throttle(db, "login:" + (request.client.host if request.client else "unknown"))
        return logged_in(response, auth.login(db, data))

    @app.get("/api/auth/me", response_model=UserView)
    def me(request: Request, owner=Depends(principal)):
        row = auth.authenticate(db, request)
        return {"owner_id": str(owner), "username": row["username"], "csrf": row["csrf"]}

    @app.get("/api/auth/sessions", response_model=list[SessionView])
    def sessions(request: Request, owner=Depends(principal)):
        return auth.list_sessions(db, owner, request.cookies.get("commander_session", ""))

    @app.delete("/api/auth/sessions/{session_id}", response_model=StatusView)
    def revoke_session(
        session_id: UUID, request: Request, response: Response, owner=Depends(principal)
    ):
        current = auth.authenticate(db, request)
        auth.revoke_session(db, owner, session_id)
        if current["session_id"] == session_id:
            response.delete_cookie("commander_session", path="/")
        return {"status": "revoked"}

    @app.post("/api/auth/reauthenticate", response_model=StatusView)
    def reauthenticate(data: Reauthentication, request: Request, owner=Depends(principal)):
        auth.reauthenticate(db, owner, request.cookies.get("commander_session", ""), data.password)
        return {"status": "reauthenticated"}

    @app.post("/api/auth/logout", response_model=StatusView)
    def logout(request: Request, response: Response, owner=Depends(principal)):
        db.one(
            "DELETE FROM auth_sessions WHERE token_hash=%s RETURNING owner_id",
            (auth.digest(request.cookies.get("commander_session", "")),),
        )
        response.delete_cookie("commander_session", path="/")
        return {"status": "signed_out"}

    @app.get("/api/memory", response_model=list[MemoryView])
    def memories(q: str = "", project_id: UUID | None = None, owner=Depends(principal)):
        return memory.list_memory(db, owner, q[:200], project_id)

    @app.get("/api/memory/search", response_model=MemorySearchView)
    def search_memory(
        q: str = Query(min_length=1, max_length=2000, pattern=r".*\S.*"),
        project_id: UUID | None = None,
        owner=Depends(principal),
    ):
        from commander.memory_sync import configured_index

        return memory.retrieve(db, owner, project_id, q, index=configured_index(settings))

    @app.get("/api/memory/index-status", response_model=MemoryIndexStatusView)
    def memory_index_status(owner=Depends(principal)):
        counts = db.one(
            "SELECT count(*) AS pending,count(*) FILTER (WHERE last_error IS NOT NULL) AS failed,min(updated_at) AS oldest_pending FROM memory_index_jobs WHERE owner_id=%s",
            (owner,),
        )
        synced = db.one(
            "SELECT max(synced_at) AS last_synced,count(*) FILTER (WHERE truncated) AS truncated FROM memory_index_state WHERE owner_id=%s",
            (owner,),
        )
        return {"configured": bool(settings.memory_index_url), **counts, **synced}

    @app.get("/api/memory/export", response_model=list[MemoryView])
    def export_memory(owner=Depends(principal)):
        return db.all("SELECT * FROM memories WHERE owner_id=%s ORDER BY observed_at", (owner,))

    @app.post("/api/memory", response_model=MemoryView)
    def add_memory(data: MemoryInput, owner=Depends(principal)):
        return memory.save_memory(db, owner, data)

    @app.put("/api/memory/{item_id}", response_model=MemoryView)
    def edit_memory(item_id: UUID, data: MemoryEdit, owner=Depends(principal)):
        return memory.save_memory(db, owner, data, item_id)

    @app.delete("/api/memory/{item_id}", response_model=StatusView)
    def delete_memory(item_id: UUID, owner=Depends(principal)):
        row = db.one(
            "DELETE FROM memories WHERE id=%s AND owner_id=%s RETURNING id", (item_id, owner)
        )
        if not row:
            raise DomainError("Memory not found", 404)
        return {"status": "deleted"}

    # Install authenticated feature routes.
    from commander.routes import install_routes

    install_routes(app, db, settings, principal, transport)
    from commander.sandbox.service import install as install_sandbox

    install_sandbox(app, db, settings, principal)
    from commander.document_intelligence.routes import install as install_documents

    install_documents(app, db, settings, principal)
    dist = Path(__file__).parent.parent / "frontend" / "dist"
    if dist.exists():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

    @app.get("/")
    def index():
        entry = dist / "index.html"
        if not entry.is_file():
            raise DomainError("Frontend build is not available", 404, "frontend_missing")
        return FileResponse(entry)

    return app
