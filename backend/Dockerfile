# Backend image: Django API + job worker. The same image runs both; the command picks the role.
# Settings come only from environment variables (see config/settings.py). No secrets in the image.
FROM python:3.12-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-eng tesseract-ocr-deu \
 && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.13.7 /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY . .
RUN uv sync --frozen --no-dev

RUN useradd --create-home --uid 10001 app \
 && mkdir -p /app/var/uploads && chown -R app /app/var
USER app

ENV PATH="/app/.venv/bin:$PATH" PYTHONPATH=/app
EXPOSE 8000

# Web role (default). Run migrations as a separate step before starting (see docs/DEPLOY.md).
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2", "--timeout", "90"]
