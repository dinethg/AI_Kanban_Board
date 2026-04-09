FROM node:20-bullseye-slim AS frontend-builder

WORKDIR /app/frontend

COPY frontend/package*.json ./
COPY frontend/package-lock.json ./

RUN npm install

COPY frontend/ ./

RUN npm run build

FROM python:3.12-slim AS runtime

RUN apt-get update \
  && apt-get install -y --no-install-recommends curl ca-certificates \
  && rm -rf /var/lib/apt/lists/*

WORKDIR /app/backend

COPY backend/pyproject.toml ./

RUN python -m pip install --upgrade pip \
  && pip install uv \
  && uv sync --no-cache

COPY backend/ ./

COPY --from=frontend-builder /app/frontend/out/. ./static/

ENV PATH="/app/backend/.venv/bin:${PATH}"

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
