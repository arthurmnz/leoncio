# `apps/desk-bot/server/` — Cérebro do DeskBot (Homelab)

Espaço reservado para o servidor Python + broker MQTT atualmente em `/home/arthurmnz/code/desk-bot/deskbot-server/`.

## Escopo do Componente
- Pacote `deskbot_server/` (`core/` com ciclo circadiano, humor, decisão de expressões, clima e relógio; `infrastructure/` com cliente MQTT, config e telemetria) e shim `cerebro.py`.
- Stack Docker (`docker-compose.yml`, `mosquitto.conf`) para execução 24/7 no Homelab.
- Consolidação da atividade dos PCs seguindo a ordem de prioridade definida em `config/computers.yaml`:
  `GAMING > CODING > MEDIA > IDLE > AWAY > OFFLINE`.

## Segurança e Integração
- Nunca versione `.env` nem arquivos de dados/telemetria (`dados/*.csv`). Use apenas `.env.example`.
- Veja o guia completo de importação via `git subtree` em [../README.md](../README.md).
