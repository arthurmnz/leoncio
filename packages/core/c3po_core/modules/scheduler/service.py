import asyncio
from collections.abc import Awaitable, Callable
from datetime import datetime
import logging
from typing import Any
from zoneinfo import ZoneInfo

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from c3po_core.modules.scheduler.config import ScheduledJob, SchedulerConfig

try:
    from whatsapp_bot.integrations.evolution import send_text
except ImportError:  # pragma: no cover

    async def send_text(to: str, text: str) -> dict[str, Any]:
        raise RuntimeError("Nenhum adaptador de envio configurado para o scheduler.")


logger = logging.getLogger(__name__)

SenderCallable = Callable[..., Awaitable[Any]]

DIAS_SEMANA = [
    "segunda-feira",
    "terça-feira",
    "quarta-feira",
    "quinta-feira",
    "sexta-feira",
    "sábado",
    "domingo",
]


def render_message(template: str, timezone: str = "America/Sao_Paulo") -> str:
    """Renderiza mensagens interpolando {dia_semana}, {data} e {hora} no fuso indicado.

    Preserva chaves arbitrárias (ex: {chave_desconhecida}) sem lançar exceções.
    """
    try:
        tz = ZoneInfo(timezone)
    except Exception:
        tz = ZoneInfo("America/Sao_Paulo")

    now = datetime.now(tz)
    dia_semana = DIAS_SEMANA[now.weekday()]
    data = now.strftime("%d/%m/%Y")
    hora = now.strftime("%H:%M")

    return (
        template.replace("{dia_semana}", dia_semana)
        .replace("{data}", data)
        .replace("{hora}", hora)
    )


async def dispatch_job(
    job: ScheduledJob,
    timezone: str = "America/Sao_Paulo",
    sender: SenderCallable | None = None,
) -> None:
    """Despacha as mensagens de um ScheduledJob para todos os destinatários."""
    rendered_text = render_message(job.message, timezone=timezone)
    dispatch_fn = sender or send_text

    for idx, recipient in enumerate(job.recipients):
        try:
            logger.info("Enviando mensagem agendada para %s (job: %s)", recipient, job.id)
            await dispatch_fn(to=recipient, text=rendered_text)
        except Exception as exc:
            logger.error("Erro ao enviar mensagem para %s (job %s): %s", recipient, job.id, exc)

        if job.delay_seconds > 0 and idx < len(job.recipients) - 1:
            await asyncio.sleep(job.delay_seconds)


class CronScheduler:
    """Gerenciador de agendamento de mensagens com APScheduler."""

    def __init__(self, sender: SenderCallable | None = None) -> None:
        self._scheduler = AsyncIOScheduler()
        self._sender = sender

    @property
    def is_running(self) -> bool:
        """Indica se o agendador está em execução."""
        return self._scheduler.running

    def start(self) -> None:
        """Inicia o agendador em background se ainda não estiver em execução."""
        if not self._scheduler.running:
            try:
                loop = asyncio.get_running_loop()
            except RuntimeError:
                try:
                    loop = asyncio.get_event_loop()
                except RuntimeError:
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
            self._scheduler._eventloop = loop
            self._scheduler.start()

    def shutdown(self, wait: bool = False) -> None:
        """Encerra o agendador."""
        if self._scheduler.running:
            self._scheduler.shutdown(wait=wait)

    def register_jobs(self, config: SchedulerConfig) -> None:
        """Registra os jobs habilitados da configuração no agendador."""
        for job in config.jobs:
            if not job.enabled:
                continue

            trigger = CronTrigger.from_crontab(job.cron, timezone=config.timezone)
            job_args = [job, config.timezone] if self._sender is None else [job, config.timezone, self._sender]
            self._scheduler.add_job(
                dispatch_job,
                trigger=trigger,
                args=job_args,
                id=job.id,
                name=job.name,
                replace_existing=True,
            )
            logger.info("Job '%s' (%s) registrado com cron '%s'.", job.name, job.id, job.cron)
