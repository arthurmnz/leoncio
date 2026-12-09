FROM python:3.11-slim

WORKDIR /app

# Evita arquivos .pyc e garante logs em tempo real no Docker (sem buffer no print)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app:/app/packages/core:/app/apps/whatsapp-bot

# Instala dependências Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia pacotes do Monorepo, shim de compatibilidade, migrations e configurações
COPY pyproject.toml alembic.ini ./
COPY alembic/ ./alembic/
COPY packages/core/ ./packages/core/
COPY apps/whatsapp-bot/ ./apps/whatsapp-bot/
COPY app/ ./app/
COPY config/ ./config/

EXPOSE 5050

CMD ["uvicorn", "whatsapp_bot.main:app", "--host", "0.0.0.0", "--port", "5050"]
