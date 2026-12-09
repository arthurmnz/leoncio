# C3PO — Monorepo Desacoplado (Core, WhatsApp Bot & DeskBot)

Assistente pessoal **C3PO** estruturado em **Monorepo desacoplado**, separando o núcleo central compartilhado (`packages/core/`) das frentes de interação (`apps/whatsapp-bot/` e `apps/desk-bot/`) e centralizando a configuração de dispositivos (`config/computers.yaml`).

---

## 📁 Estrutura do Monorepo

```text
whatsApp-bot/
├── config/
│   ├── computers.yaml                 # Perfis dos PCs (windows, cachyos) e regras de atividade
│   ├── computers.example.yaml         # Modelo seguro de configuração de computadores
│   └── scheduled_messages.json        # Configuração dos jobs agendados (Cron)
├── packages/
│   └── core/                          # Pacote compartilhado `c3po_core`
│       ├── pyproject.toml
│       └── c3po_core/
│           ├── agent/                 # Agente conversacional e interface de memória
│           ├── api/                   # Estrutura base REST (/v1) e WebSocket (/ws)
│           ├── core/                  # Criptografia (Fernet/HMAC) e memória no Redis
│           ├── db/                    # Modelos SQLAlchemy, RBAC, seed e repositórios
│           └── modules/
│               ├── devices_control/   # Wake-on-LAN, SSH e loader do computers.yaml
│               ├── jobs_career/       # Base compartilhada do módulo de vagas e carreira
│               └── scheduler/         # APScheduler (CronScheduler), config e runner CLI
├── apps/
│   ├── whatsapp-bot/                  # Frente WhatsApp (`whatsapp_bot`)
│   │   ├── pyproject.toml
│   │   └── whatsapp_bot/
│   │       ├── main.py                # FastAPI principal (inclui /webhook, /v1 e /ws)
│   │       ├── api/webhook/           # Pipeline em 4 camadas (parser, triage, handlers, responder)
│   │       └── integrations/evolution/# Client HTTP (async/sync) para Evolution API
│   └── desk-bot/                      # Frente DeskBot (estrutura preparada para subtree)
│       ├── README.md                  # Guia de integração via `git subtree` sem segredos
│       ├── iot/                       # Firmware ESP32 + ILI9341 (futuro `deskbot/`)
│       ├── server/                    # Cérebro Homelab + Mosquitto (futuro `deskbot-server/`)
│       └── pc-agent/                  # Agente PC Windows/CachyOS (futuro `deskbot-pc/`)
├── app/                               # Shim limpo de compatibilidade retroativa (`app.*`)
├── alembic/                           # Migrações de banco de dados apontando para `c3po_core.db`
├── tests/                             # Suíte de testes automatizados (pytest)
├── alembic.ini
├── pyproject.toml                     # Configuração central do Monorepo e pytest
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

---

## 🚀 Principais Componentes

1. **Núcleo Compartilhado (`packages/core/` -> `c3po_core`)**
   - **Criptografia & RBAC (`core/`, `db/`):** Hash determinístico HMAC-SHA256 para busca O(1), criptografia reversível Fernet do `remoteJid` e controle de permissões por `Role`/`Permission`.
   - **Memória Redis (`core/memory.py`):** Histórico conversacional por usuário com TTL de 24h.
   - **Controle de Dispositivos (`modules/devices_control/`):** Wake-on-LAN, controle SSH e carregamento validado (Pydantic v2) de `config/computers.yaml` com prioridade `GAMING > CODING > MEDIA > IDLE > AWAY > OFFLINE`.
   - **Agendador (`modules/scheduler/`):** Cron Jobs via APScheduler com templates `{dia_semana}`, `{data}` e `{hora}`.
   - **APIs Base (`api/v1/`, `api/ws/`):** Health check REST em `GET /v1/health` e canal WebSocket em `/ws/events`.

2. **Frente WhatsApp (`apps/whatsapp-bot/` -> `whatsapp_bot`)**
   - Recepção de eventos `messages.upsert` em `POST /webhook`.
   - Triagem RBAC e comandos administrativos (`/help`, `/registrar`, `/ligar-win`, `/desligar-win`, `/reiniciar-win`, `/status-win`).
   - Client Evolution API com fallback v2 -> v1, resolução do 9º dígito brasileiro e redação de segredos em logs/exceções.

3. **Frente DeskBot (`apps/desk-bot/`)**
   - Diretórios `iot/`, `server/` e `pc-agent/` preparados para receber os componentes de `/home/arthurmnz/code/desk-bot` via `git subtree` preservando histórico e bloqueando segredos (`.env`, `secrets.h`). Consulte [apps/desk-bot/README.md](apps/desk-bot/README.md).

---

## ⚙️ Configuração e Variáveis de Ambiente

Crie um arquivo `.env` na raiz com base no `.env.example` (nunca versione `.env` nem `secrets.h`):

- **Evolution API & Servidor:** `EVOLUTION_API_URL`, `EVOLUTION_API_KEY`, `EVOLUTION_INSTANCE`, `PORT`
- **Redis & PostgreSQL:** `CACHE_REDIS_URI`, `DATABASE_URL`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`
- **Segurança & RBAC:** `ENCRYPTION_KEY`, `HMAC_SECRET`, `SYSTEM_REGISTRATION_PASSWORD`, `ADMIN_REMOTE_JIDS`
- **Computadores (`config/computers.yaml`):** `WIN_MNZ_*`, `CACHYOS_*`, `DESKBOT_BROKER`

---

## 🛠️ Como Executar no Monorepo

### 1. Servidor FastAPI (Webhook + APIs `/v1` e `/ws`)
```bash
./venv/bin/uvicorn whatsapp_bot.main:app --host 0.0.0.0 --port 5050 --reload
```
*(Compatibilidade retroativa: `uvicorn app.main:app` continua funcionando via shim em `app/`.)*

### 2. Agendador Independente (Cron Runner)
```bash
./venv/bin/python -m c3po_core.modules.scheduler.runner
```
*(Opcional: informe um arquivo JSON alternativo como primeiro argumento.)*

### 3. Docker Compose (Agent + Redis + PostgreSQL)
```bash
docker compose up -d
```

### 4. Migrações Alembic
```bash
./venv/bin/alembic upgrade head
```

### 5. Suíte de Testes
```bash
./venv/bin/pytest -v
```
