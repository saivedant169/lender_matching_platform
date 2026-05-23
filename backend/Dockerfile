# Python 3.12 (stable wheels for psycopg) — the app itself runs on 3.12+.
FROM python:3.12-slim

WORKDIR /app

# Install dependencies first for better layer caching. The -postgres variant adds
# the psycopg driver used against the PostgreSQL service in docker-compose.
COPY requirements.txt requirements-postgres.txt ./
RUN pip install --no-cache-dir -r requirements-postgres.txt

COPY app ./app

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
