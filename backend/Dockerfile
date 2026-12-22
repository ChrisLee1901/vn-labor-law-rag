# syntax=docker/dockerfile:1
# Backend FastAPI (app.main:app). Build context = backend/.
# Luật cứng: không cài torch / transformers / langchain ở đây; mọi thứ nặng nằm ở pipelines/ và kaggle/.

FROM python:3.12-slim AS builder
COPY --from=ghcr.io/astral-sh/uv:0.11.19 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never
WORKDIR /app

# Lớp phụ thuộc: chỉ đổi khi pyproject.toml / uv.lock đổi.
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-install-project
# pyproject không khai báo uvicorn (Vercel tự có server); image cần tự cài.
# shortcut: uvicorn không bị khóa trong uv.lock, nâng cấp bằng cách thêm vào pyproject.toml khi muốn khóa phiên bản.
RUN --mount=type=cache,target=/root/.cache/uv \
    uv pip install --python /app/.venv/bin/python "uvicorn[standard]>=0.30,<1"

FROM python:3.12-slim AS runtime
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app
WORKDIR /app

RUN useradd --system --uid 10001 --no-create-home app
COPY --from=builder /app/.venv /app/.venv
COPY app ./app
USER app

EXPOSE 8000
# /api/health luôn trả 200 (lỗi DB báo bằng db="down"), nên healthcheck chỉ xác nhận tiến trình còn sống.
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/api/health', timeout=4)"]

# Một worker: pool Postgres và rate limit đã đủ cho demo; tăng --workers khi cần (mỗi worker mở 1 pool riêng).
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-server-header", "--proxy-headers", "--forwarded-allow-ips", "*", "--timeout-keep-alive", "30"]
