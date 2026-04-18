# Stage 1: Cài đặt các dependencies
FROM python:3.11-slim as builder

# Cài đặt các gói hệ thống cần thiết cho psycopg2 và các thư viện khác
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Cài đặt uv để quản lý package
RUN pip install uv

# Copy file pyproject.toml và cài đặt dependencies
# Sử dụng uv.lock (nếu có) để cài đặt chính xác phiên bản
COPY pyproject.toml uv.lock* ./
RUN uv pip sync --no-cache --system

# Stage 2: Tạo image cuối cùng
FROM python:3.11-slim

WORKDIR /app

# Tạo một user không phải root để chạy ứng dụng
RUN useradd --create-home appuser
USER appuser

# Copy virtual environment từ builder stage
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy mã nguồn ứng dụng và các artifacts
COPY --chown=appuser:appuser ./app ./app
COPY --chown=appuser:appuser ./model_artifacts ./model_artifacts

# Expose port mà ứng dụng sẽ chạy
EXPOSE 8000

# Lệnh để khởi chạy ứng dụng FastAPI với Uvicorn
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
