FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.13.0 /uv /usr/local/bin/uv
WORKDIR /app
COPY backend /app/backend
RUN uv sync --project backend --locked --no-dev
CMD ["sh", "-c", "uv run --project backend --no-sync python -m app.cli migrate && exec uv run --project backend --no-sync uvicorn app.main:create_app --factory --host 0.0.0.0 --port 8000"]
