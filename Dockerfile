FROM python:3.12-slim

WORKDIR /app

RUN addgroup --system acm && adduser --system --ingroup acm acm

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
    fastapi==0.110.0 \
    uvicorn[standard]==0.27.0 \
    gunicorn==21.2.0 \
    sqlalchemy[asyncio]==2.0.28 \
    asyncpg==0.29.0 \
    alembic==1.13.1 \
    pydantic==2.6.3 \
    pydantic-settings==2.2.1 \
    redis==5.0.3 \
    httpx==0.27.0 \
    yfinance==0.2.36 \
    pandas==2.2.1 \
    numpy==1.26.4 \
    structlog==24.1.0

COPY . .

ENV PYTHONPATH=/app

USER acm

CMD ["uvicorn", "services.observatory.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
