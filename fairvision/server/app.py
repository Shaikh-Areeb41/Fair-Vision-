import asyncio
import json
import os
from pathlib import Path
from urllib.parse import urlparse

import psycopg
from fastapi import FastAPI, Request, Response, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from fairvision import __version__
from fairvision.agent.runner import MemoryRecorder
from fairvision.server import schemas
from fairvision.server.checks import HOSTED_LIMIT, Checks, Problem
from fairvision.server.record import as_html, record

MAX_UPLOAD = 200 * 1024 * 1024


def create_app(database_url: str | None = None, allowed_hosts: list[str] | None = None,
               data_dir: str | Path | None = None, max_upload: int = MAX_UPLOAD) -> FastAPI:
    database_url = database_url or os.environ.get("DATABASE_URL")
    hosts = allowed_hosts or os.environ.get("FAIRVISION_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
    folder = Path(data_dir or os.environ.get("FAIRVISION_DATA_DIR") or Path.home() / ".fairvision")
    hosted_limit = int(os.environ.get("FAIRVISION_DAILY_AI_CHECKS") or HOSTED_LIMIT)
    state: dict = {}

    def checks() -> Checks:
        # Built on first use, so that the health check can report a database that is down.
        if "checks" not in state:
            if database_url:
                from fairvision.server.store import PostgresRecorder

                store = PostgresRecorder(database_url)
            else:
                store = MemoryRecorder()
            state["checks"] = Checks(folder, store, os.environ.get("FAIRVISION_MODEL") or None,
                                     hosted_limit)
        return state["checks"]

    app = FastAPI(title="FairVision", version=__version__)

    @app.middleware("http")
    async def same_origin(request: Request, call_next):
        origin = request.headers.get("origin")
        if origin and request.method not in ("GET", "HEAD", "OPTIONS") and urlparse(origin).hostname not in hosts:
            return JSONResponse({"detail": {"code": "origin", "message": "Request from another site."}}, 403)
        return await call_next(request)

    app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts)

    @app.exception_handler(Problem)
    def problem(_: Request, error: Problem):
        return JSONResponse({"detail": {"code": error.code, "message": error.message}}, error.status)

    @app.get("/api/health")
    def health(response: Response) -> dict[str, str]:
        status = "not configured"
        if database_url:
            try:
                with psycopg.connect(database_url, connect_timeout=2) as connection:
                    connection.execute("SELECT 1")
                status = "ok"
            except psycopg.Error:
                status = "unreachable"
                response.status_code = 503
        return {"version": __version__, "database": status}

    # Plain functions run in worker threads, so model work never blocks the event loop.
    @app.post("/api/files", status_code=201)
    def add_file(file: UploadFile) -> schemas.FileOut:
        content = file.file.read(max_upload + 1)
        if len(content) > max_upload:
            raise Problem("too_large", "The file is larger than 200 MB.", 413)
        return checks().add_file(file.filename or "", content)

    @app.post("/api/sample", status_code=201)
    def add_sample() -> schemas.FileOut:
        return checks().add_sample()

    @app.get("/api/files/{file_id}/preview")
    def preview(file_id: str) -> schemas.PreviewOut:
        return checks().preview(file_id)

    @app.get("/api/checks")
    def recent() -> list[schemas.Recent]:
        return checks().recent()

    @app.post("/api/checks", status_code=201)
    def start(body: schemas.CheckIn) -> schemas.Created:
        return schemas.Created(id=checks().start(body))

    @app.get("/api/checks/{check_id}")
    def get(check_id: str) -> schemas.CheckOut:
        return checks().get(check_id)

    @app.get("/api/checks/{check_id}/events")
    async def events(check_id: str):
        done = checks().get(check_id)
        run = checks().runs.get(check_id)

        async def stream():
            if run is None:
                for step in done.steps:
                    yield f"data: {json.dumps({'type': 'step', 'step': step.model_dump()})}\n\n"
                yield f"data: {json.dumps({'type': 'end', 'status': done.status})}\n\n"
                return
            sent = 0
            while True:
                while sent < len(run.events):
                    event = run.events[sent]
                    sent += 1
                    yield f"data: {json.dumps(event)}\n\n"
                    if event["type"] == "end":
                        return
                await asyncio.sleep(0.1)

        return StreamingResponse(stream(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})

    @app.post("/api/checks/{check_id}/stop", status_code=204)
    def stop(check_id: str) -> None:
        checks().stored(check_id)
        if run := checks().runs.get(check_id):
            run.stop.set()

    @app.get("/api/checks/{check_id}/view")
    def view(check_id: str, name: str, gender: bool = True, sim: bool = True, flip: bool = False,
             loans: int = 300) -> schemas.ViewOut:
        return checks().view(check_id, name, gender, sim, flip, loans)

    @app.get("/api/checks/{check_id}/people/{row}")
    def person(check_id: str, row: int, name: str, gender: bool = True, sim: bool = True,
               loans: int = 300) -> schemas.PersonOut:
        return checks().person(check_id, row, name, gender, sim, loans)

    @app.post("/api/checks/{check_id}/decision")
    def decide(check_id: str, body: schemas.DecisionIn) -> schemas.Decision:
        return checks().decide(check_id, body)

    @app.get("/api/checks/{check_id}/record")
    def export(check_id: str, format: str = "html"):
        check = checks().get(check_id)
        name = f"fairvision-record.{'json' if format == 'json' else 'html'}"
        headers = {"Content-Disposition": f'attachment; filename="{name}"'}
        if format == "json":
            return JSONResponse(record(check), headers=headers)
        return HTMLResponse(as_html(check), headers=headers)

    @app.delete("/api/checks/{check_id}", status_code=204)
    def delete(check_id: str) -> None:
        checks().delete(check_id)

    return app
