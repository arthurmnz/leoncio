# `whatsapp-bot` (`apps/whatsapp-bot/`)

Frente WhatsApp do Monorepo C3PO, responsável por receber webhooks da **Evolution API** e enviar mensagens de volta ao WhatsApp, delegando inteligência, memória, RBAC, agendamentos e controle de dispositivos para `c3po-core` (`packages/core/`).

## Estrutura
- `whatsapp_bot/main.py`: aplicação FastAPI (`whatsapp_bot.main:app`) integrando `/webhook`, `/v1`, `/ws` e o lifespan (`init_db` + `CronScheduler`).
- `whatsapp_bot/api/webhook/`: pipeline em 4 camadas (`parser`, `triage`, `handlers`, `responder`).
- `whatsapp_bot/integrations/evolution/`: client assíncrono/síncrono da Evolution API (`send_text`, `send_text_sync`).

## Execução
```bash
uvicorn whatsapp_bot.main:app --host 0.0.0.0 --port 5050
```
