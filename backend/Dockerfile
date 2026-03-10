FROM python:3.12-slim

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
COPY app ./app
COPY alembic.ini ./
COPY alembic ./alembic
COPY start.sh ./start.sh

RUN pip install --upgrade pip && pip install . && chmod +x /app/start.sh

EXPOSE 8000

CMD ["/app/start.sh"]

