# `c3po-core` (`packages/core/`)

Núcleo central compartilhado do Monorepo C3PO.

## Responsabilidades
- `c3po_core/agent/`: agente conversacional e re-exportação de memória.
- `c3po_core/core/`: criptografia (`Fernet`, `HMAC-SHA256`, validação de senha) e memória de curto prazo no Redis.
- `c3po_core/db/`: sessão SQLAlchemy, modelos ORM (`User`, `Role`, `Permission`), seed RBAC e repositórios.
- `c3po_core/modules/scheduler/`: agendamento Cron com APScheduler e templates dinâmicos.
- `c3po_core/modules/devices_control/`: controle remoto de dispositivos (Wake-on-LAN, SSH) e leitura de `config/computers.yaml`.
- `c3po_core/modules/jobs_career/`: estrutura base para módulo compartilhado de vagas, currículos e carreira.
- `c3po_core/api/`: rotas base REST `/v1` e WebSocket `/ws`.
