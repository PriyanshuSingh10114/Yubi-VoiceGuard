FROM node:22.13.1-bookworm-slim@sha256:83fdfa2a4de32d7f8d79829ea259bd6a4821f8b2d123204ac467fbe3966450fc AS frontend
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM ghcr.io/astral-sh/uv:0.13.6@sha256:af22a52f5eafef3d78e551599d405c02df61919d18028f0cea8eda93bc9986d0 AS uv
FROM python:3.12.16-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64 AS backend
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_PYTHON_DOWNLOADS=never UV_LINK_MODE=copy
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY src/ src/
RUN uv sync --locked --no-dev --no-editable

FROM python:3.12.16-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64
WORKDIR /app
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1 VOICEGUARD_DB=sqlite:////data/voiceguard.db
RUN groupadd --system voiceguard && useradd --system --gid voiceguard voiceguard \
    && mkdir /data && chown voiceguard:voiceguard /data
COPY --from=backend /app/.venv /app/.venv
COPY --from=frontend /build/dist frontend/dist/
COPY policies/ policies/
COPY data/samples/ data/samples/
COPY data/phase2-semantic.json data/phase2-semantic.json
COPY benchmarks/results/http-phase2.json benchmarks/results/acceptance-core.json benchmarks/results/acceptance-persist-100k.json benchmarks/results/acceptance-http-final-spot.json benchmarks/results/
COPY migrations/ migrations/
COPY alembic.ini ./
COPY scripts/evaluation.py scripts/evaluation.py
USER voiceguard
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/ready', timeout=2)"]
CMD ["python", "scripts/evaluation.py", "--host", "0.0.0.0"]
