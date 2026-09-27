# syntax=docker/dockerfile:1
# Wildfire sensor network simulator: FastAPI + built React UI in one image.

FROM node:22-slim AS ui
WORKDIR /ui
COPY ui/package.json ui/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY ui/ ./
RUN npm run build

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    SIM_MAX_SCENARIOS=20000 SIM_OPT_MAX_SCENARIOS=800 SIM_RESULTS_DIR=/tmp/results PORT=8000
WORKDIR /app
# libexpat: needed by the GDAL build inside the rasterio wheels (DEM / WorldCover reads)
RUN apt-get update && apt-get install -y --no-install-recommends libexpat1 && rm -rf /var/lib/apt/lists/*
COPY pyproject.toml ./
COPY simulation/ simulation/
RUN pip install --no-cache-dir -e . && useradd --create-home --uid 10001 app && mkdir -p /tmp/results && chown app /tmp/results /app/simulation/data
COPY --from=ui /ui/dist ui/dist
USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request,os;urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/api/health',timeout=4)"
CMD ["sh", "-c", "uvicorn simulation.api.server:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips='*'"]
