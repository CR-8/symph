FROM python:3.12-slim AS builder

WORKDIR /build

RUN pip install --no-cache-dir uv

COPY core/pyproject.toml core/uv.lock ./
RUN uv sync --no-dev --frozen

COPY core/ .
RUN uv build

FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir uv

COPY --from=builder /build/dist/*.whl /tmp/
RUN uv pip install --system /tmp/*.whl

RUN mkdir -p /data /media /transcode_cache

ENV SYMPH_SERVER__HOST=0.0.0.0
ENV SYMPH_SERVER__PORT=8000
ENV SYMPH_DATABASE__URL=sqlite+aiosqlite:////data/symph.db
ENV SYMPH_STORAGE__LIBRARY_PATH=/media
ENV SYMPH_STORAGE__TEMP_PATH=/transcode_cache
ENV SYMPH_STREAMING__CACHE_DIR=/transcode_cache
ENV SYMPH_DATA_DIR=/data
ENV SYMPH_AUTH__ENABLED=false
ENV SYMPH_AUTH__JWT_SECRET=change-me-in-production

EXPOSE 8000

VOLUME ["/data", "/media"]

CMD ["uvicorn", "symph.api.app:create_app", "--host", "0.0.0.0", "--port", "8000", "--factory"]
