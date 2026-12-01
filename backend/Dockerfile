FROM ghcr.io/astral-sh/uv:0.6.17 AS uv
FROM python:3.12-slim AS builder

COPY --from=uv /uv /uvx /bin/
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy
WORKDIR /build
COPY requirements.txt ./requirements.txt
RUN uv venv /opt/venv && uv pip install --python /opt/venv/bin/python -r requirements.txt

FROM python:3.12-slim AS runtime
ENV PATH="/opt/venv/bin:$PATH" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN groupadd --system app && useradd --system --gid app --home-dir /app app
COPY --from=builder /opt/venv /opt/venv
COPY app ./app
COPY migrations ./migrations
COPY alembic.ini ./alembic.ini
COPY seed.py ./seed.py
COPY prompts ./prompts
COPY data ./data
RUN mkdir -p /app/data && chown -R app:app /app
USER app
EXPOSE 8000
CMD ["sh", "-c", "python -m alembic upgrade head && python seed.py && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
