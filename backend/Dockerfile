FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml README.md ./
COPY app ./app
COPY alembic.ini ./
COPY alembic ./alembic
COPY start.sh ./start.sh

RUN pip install --upgrade pip && pip install . && chmod +x /app/start.sh

EXPOSE 8000

CMD ["/app/start.sh"]

