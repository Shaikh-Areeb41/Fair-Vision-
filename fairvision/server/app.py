import os

import psycopg
from fastapi import FastAPI, Response
from starlette.middleware.trustedhost import TrustedHostMiddleware

from fairvision import __version__


def create_app(database_url: str | None = None, allowed_hosts: list[str] | None = None) -> FastAPI:
    database_url = database_url or os.environ.get("DATABASE_URL")
    hosts = allowed_hosts or os.environ.get("FAIRVISION_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")

    app = FastAPI(title="FairVision", version=__version__)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts)

    @app.get("/api/health")
    def health(response: Response) -> dict[str, str]:
        state = "not configured"
        if database_url:
            try:
                with psycopg.connect(database_url, connect_timeout=2) as connection:
                    connection.execute("SELECT 1")
                state = "ok"
            except psycopg.Error:
                state = "unreachable"
                response.status_code = 503
        return {"version": __version__, "database": state}

    return app
