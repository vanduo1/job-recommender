# Job recommender system

API gợi ý việc làm (FastAPI + PostgreSQL + mô hình embedding / CF).

## Cài đặt nhanh

1. Python theo `.python-version` (hoặc tương thích).
2. `uv sync` (hoặc cài dependency từ `pyproject.toml`).
3. Sao chép `/.env.example` thành `/.env` và chỉnh `DATABASE_URL`.
4. Áp dụng schema: `setup.sql` (tùy môi trường).
5. Chạy API: `uv run uvicorn app.main:app --reload` (hoặc entrypoint trong `Dockerfile`).

## Biến môi trường

Xem `/.env.example`.

## Lưu ý

- Không commit file `/.env` (chứa thông tin kết nối DB).
- Nếu `/.env` từng được đẩy lên remote, nên đổi mật khẩu / chuỗi kết nối DB.
