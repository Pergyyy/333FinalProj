FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY wordguess ./wordguess

# The commit SHA is baked in so /health can report which version is live.
ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION} \
    PORT=10000

RUN useradd --create-home appuser
USER appuser

EXPOSE 10000

# One worker: games are kept in memory, so every request must reach the same process.
CMD gunicorn --bind 0.0.0.0:${PORT} --workers 1 --threads 4 wordguess.app:app
