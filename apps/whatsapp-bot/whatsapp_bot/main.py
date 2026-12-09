from contextlib import asynccontextmanager
import logging
import os

from dotenv import load_dotenv
from fastapi import FastAPI
import uvicorn

from c3po_core.api.v1 import router as v1_router
from c3po_core.api.ws import router as ws_router
from c3po_core.db.seed import init_db
from c3po_core.modules.scheduler import CronScheduler, load_scheduler_config
from whatsapp_bot.api.webhook import router as webhook_router

load_dotenv()

PORT = int(os.environ.get("PORT", 5000))

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Ciclo de vida da aplicação FastAPI: inicializa banco/RBAC e gerencia o CronScheduler."""
    logger.info("Inicializando banco de dados e RBAC no lifespan do FastAPI...")
    try:
        init_db()
        logger.info("Banco de dados e seed RBAC inicializados com sucesso.")
    except Exception as exc:
        logger.error("Erro ao inicializar banco de dados no lifespan: %s", exc)

    logger.info("Iniciando CronScheduler no lifespan do FastAPI...")
    scheduler = CronScheduler()
    try:
        config = load_scheduler_config("config/scheduled_messages.json")
        scheduler.start()
        scheduler.register_jobs(config)
        logger.info("CronScheduler iniciado com sucesso.")
    except Exception as exc:
        logger.error("Erro ao iniciar CronScheduler: %s", exc)

    yield

    logger.info("Encerrando CronScheduler...")
    scheduler.shutdown()


app = FastAPI(title="C3PO – Webhook", lifespan=lifespan)
app.include_router(webhook_router)
app.include_router(v1_router)
app.include_router(ws_router)

if __name__ == "__main__":
    print("C3PO rodando na porta 5000...")
    uvicorn.run(app, host="0.0.0.0", port=PORT)
