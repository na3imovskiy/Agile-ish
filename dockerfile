FROM python:3.14-slim

COPY --from=ghcr.io/astral-sh/uv:0.12.15 /uv /uvx /bin/

WORKDIR /app

COPY pyproject.toml uv.lock ./

RUN uv sync --no-dev --no-install-project

COPY alembic/ ./alembic/
COPY alembic.ini entrypoint.sh ./
COPY src/ ./src/

ENV PYTHONPATH=/app/src
ENV PATH="/app/.venv/bin:$PATH"

RUN chmod +x entrypoint.sh
ENTRYPOINT ["./entrypoint.sh"]