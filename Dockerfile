FROM ghcr.io/astral-sh/uv:0.13.9 AS uv

FROM python:3.13.18-slim
COPY --from=uv /uv /bin/uv
ENV UV_PYTHON_DOWNLOADS=never UV_LINK_MODE=copy
WORKDIR /app
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --locked --no-dev --no-install-project
COPY fairvision fairvision
RUN uv sync --locked --no-dev --no-editable
RUN mkdir /data && chown nobody /data
ENV FAIRVISION_DATA_DIR=/data
USER nobody
EXPOSE 8000
CMD ["/app/.venv/bin/uvicorn", "fairvision.server.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
