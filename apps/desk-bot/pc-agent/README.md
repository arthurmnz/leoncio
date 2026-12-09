# `apps/desk-bot/pc-agent/` — Agente de Atividade dos PCs (Windows e CachyOS)

Espaço reservado para o agente monitor de processos e presença atualmente em `/home/arthurmnz/code/desk-bot/deskbot-pc/`.

## Escopo do Componente
- Pacote `deskbot_pc/` (`catalogs.py`, `classifier.py`, `config.py`, `mqtt_client.py`, `platform/windows.py`, `platform/linux.py`) e shim `agent_pc.py`.
- Publica estado de atividade (`GAMING`, `CODING`, `MEDIA`, `IDLE`, `AWAY`, com Last Will `OFFLINE`) em `desk/pc/<computer_id>/activity`.
- Catálogos e parâmetros de identificação dos perfis `windows` e `cachyos` espelhados em `config/computers.yaml`.

## Segurança
- Nunca versione `.env` nem `.venv/`. Utilize apenas `.env.example` com `DESKBOT_BROKER` e `DESKBOT_NOME`.
- Veja o guia completo de importação via `git subtree` em [../README.md](../README.md).
