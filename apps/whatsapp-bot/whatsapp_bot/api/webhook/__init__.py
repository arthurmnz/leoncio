from c3po_core.core.memory import append_messages
from c3po_core.modules.devices_control import (
    get_windows_status,
    restart_windows,
    shutdown_windows,
    wake_windows,
)
from whatsapp_bot.api.webhook.parser import EvolutionWebhookParser
from whatsapp_bot.api.webhook.responder import WebhookResponder
from whatsapp_bot.api.webhook.router import evolution_webhook, router, sanitize_message_for_log
from whatsapp_bot.api.webhook.schemas import ActionType, ExecutionResult, TriageDecision, WebhookEvent
from whatsapp_bot.api.webhook.triage import (
    COMMAND_ALIASES,
    COMMAND_PERMISSIONS,
    KNOWN_COMMANDS,
    WebhookTriageEngine,
)
from whatsapp_bot.integrations.evolution import send_text

commands = KNOWN_COMMANDS

__all__ = [
    "router",
    "evolution_webhook",
    "sanitize_message_for_log",
    "commands",
    "KNOWN_COMMANDS",
    "COMMAND_ALIASES",
    "COMMAND_PERMISSIONS",
    "ActionType",
    "WebhookEvent",
    "TriageDecision",
    "ExecutionResult",
    "EvolutionWebhookParser",
    "WebhookTriageEngine",
    "WebhookResponder",
    "send_text",
    "append_messages",
    "wake_windows",
    "shutdown_windows",
    "restart_windows",
    "get_windows_status",
]
