# Every version is pinned, so today's build and next year's build start from the same place.
FROM ghcr.io/astral-sh/uv:0.7.12 AS uv

FROM python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2 AS base
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_LINK_MODE=copy \
    PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app
RUN useradd --create-home app

# Dependencies first: this layer is rebuilt only when the lock file changes.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-install-project

COPY README.md ./
COPY src ./src
RUN uv sync --locked
# Owned by the app user, so the volume mounted here is writable on any system.
RUN mkdir data && chown app:app data

# Test image: adds the development tools and the tests.
FROM base AS test
RUN uv sync --locked --group dev
COPY factory ./factory
COPY observer ./observer
COPY tests ./tests
USER app
CMD ["pytest"]

# App image: only what is needed to run. Last stage, so it is the default.
FROM base AS app
USER app
CMD ["python", "-m", "focus_factory", "run"]
