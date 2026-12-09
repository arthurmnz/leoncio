# `apps/desk-bot/` — Frente DeskBot (IoT, Server e PC-Agent)

Este diretório prepara a estrutura do Monorepo para receber os três módulos do projeto **DeskBot** atualmente mantidos no repositório externo `/home/arthurmnz/code/desk-bot`.

## Mapeamento de Origem -> Destino

| Diretório Atual (`/home/arthurmnz/code/desk-bot`) | Destino no Monorepo (`apps/desk-bot/`) | Responsabilidade |
|---|---|---|
| `deskbot/` | `apps/desk-bot/iot/` | Firmware ESP32 + display TFT ILI9341 (`deskbot.ino`, PlatformIO, expressões faciais e cliente MQTT) |
| `deskbot-server/` | `apps/desk-bot/server/` | Cérebro do robô no Homelab (`deskbot_server/`, `cerebro.py`, Mosquitto, humor, clima, relógio) |
| `deskbot-pc/` | `apps/desk-bot/pc-agent/` | Agente monitor de atividade nos PCs Windows e CachyOS (`deskbot_pc/`, `agent_pc.py`, telemetria MQTT) |

## Estratégia de Integração Preservando o Histórico Git (Sem Segredos)

Para incorporar cada componente preservando o histórico de commits do repositório original sem copiar segredos nem arquivos locais, utilize `git subtree` (ou `git filter-repo` seguido de `git subtree add`):

### 1. Pré-requisitos de Segurança (Checklist Obrigatório)
- Verifique que `.gitignore` na raiz do Monorepo bloqueia `.env`, `.env.*` (exceto `.env.example`), `secrets.h`, `**/secrets.h`, `.venv/`, `venv/` e logs `*.csv`.
- Nunca importe arquivos reais `.env`, `secrets.h`, `deskbot_log.csv` ou diretórios `.venv/`.
- Mantenha apenas arquivos de exemplo seguros (`.env.example`, `secrets.h.example`).

### 2. Importação via `git subtree` (por subpasta com histórico limpo)

Exemplo usando um clone temporário filtrado com `git subtree split` para cada pasta do repositório de origem:

```bash
# 1. Em um clone temporário de /home/arthurmnz/code/desk-bot, extraia ramos isolados por componente:
git clone /home/arthurmnz/code/desk-bot /tmp/desk-bot-migration
cd /tmp/desk-bot-migration

git subtree split --prefix=deskbot -b split-iot
git subtree split --prefix=deskbot-server -b split-server
git subtree split --prefix=deskbot-pc -b split-pc-agent

# 2. No Monorepo (/home/arthurmnz/code/whatsApp-bot), adicione o remote temporário e importe cada subtree:
cd /home/arthurmnz/code/whatsApp-bot
git remote add deskbot-origin /tmp/desk-bot-migration
git fetch deskbot-origin

git subtree add --prefix=apps/desk-bot/iot deskbot-origin split-iot
git subtree add --prefix=apps/desk-bot/server deskbot-origin split-server
git subtree add --prefix=apps/desk-bot/pc-agent deskbot-origin split-pc-agent

git remote remove deskbot-origin
```

### 3. Pós-migração e Integração com o Núcleo
- Centralize perfis e regras de prioridade (`GAMING > CODING > MEDIA > IDLE > AWAY > OFFLINE`) em `config/computers.yaml`.
- Conecte o `apps/desk-bot/server/` aos endpoints `/v1` e `/ws` de `packages/core/` (`c3po_core`).
