# Arquitetura Oficial do Monorepo — Assistente Pessoal C3PO

> **Documento Técnico de Arquitetura**  
> **Escopo:** Unificação dos ecossistemas `whatsApp-bot` e `desk-bot` em um Monorepo desacoplado centrado no Homelab  
> **Status:** Arquitetura Oficial de Referência & Guia de Migração  

---

## 1. Visão Geral e Estrutura do Monorepo Desacoplado

O projeto **C3PO** evolui de dois repositórios independentes (`whatsApp-bot` e `desk-bot`) para um **Assistente Pessoal Cognitivo Único**, hospedado 24/7 no **Homelab** (Docker / Umbrel). O princípio arquitetural central é a separação estrita entre o **Cérebro Central (`packages/core/`)** — detentor de uma **Persona única**, **identidade unificada (`user_id`)**, **memória compartilhada** e **skills reutilizáveis** — e as **Frentes de Interação (`apps/`)**, que atuam como adaptadores finos de entrada e saída (WhatsApp, DeskBot físico na mesa e interfaces HTTP/WebSocket).

### 1.1. Árvore Completa do Monorepo

```text
c3po-monorepo/
├── ARCHITECTURE.md                       # Documentação oficial da arquitetura
├── docker-compose.yml                    # Stack unificada no Homelab (Core, Redis, Postgres, Mosquitto, Edge AI)
├── .env.example                          # Modelo global de variáveis de ambiente (sem segredos)
│
├── config/                               # Configuração declarativa centralizada
│   ├── computers.yaml                    # Inventário de PCs (windows/cachyos), regras atividade->expressão e WOL/SSH
│   ├── scheduled_messages.json           # Jobs Cron do scheduler com roteamento via Broadcast Dispatcher
│   └── persona.yaml                      # Definição da Persona única C3PO, voz TTS e diretrizes comportamentais
│
├── packages/
│   └── core/                             # Cérebro Central no Homelab (Python / FastAPI)
│       ├── identity/                     # Resolução multicanal -> user_id canônico + RBAC + Criptografia
│       ├── persona/                      # Motor de Persona única + injeção de contexto situacional em tempo real
│       ├── memory/                       # Curto prazo (Redis por user_id) + Episódica/Rotina + Sleep Consolidation
│       ├── broadcast/                    # Broadcast Dispatcher com opt-out / exclusão de frentes por usuário
│       ├── skills/                       # Skills compartilhadas agnósticas de frente
│       │   ├── scheduler/                # APScheduler (Cron 5 campos, templates PT-BR) -> Broadcast Dispatcher
│       │   ├── devices_control/          # WOL (Magic Packet) + SSH (Paramiko) guiados por config/computers.yaml
│       │   ├── jobs_career/              # Gestão de perfil, parsing/tailoring/render de CV, matching e entrevistas
│       │   └── finance/                  # Registro e consulta de finanças pessoais (em evolução no agente)
│       ├── api/
│       │   ├── v1/                       # API REST (/v1/auth, /v1/chat, /v1/events, /v1/preferences/broadcast, etc.)
│       │   └── ws/                       # WebSockets & Socket Gateway (/ws/chat, /ws/audio, /ws/vision)
│       └── edge_ai/                      # Clientes assíncronos para modelos locais no Homelab
│           ├── whisper_client.py         # STT local (Whisper) para voz do DeskBot e áudios do WhatsApp
│           ├── tts_client.py             # TTS neural local para resposta falada da Persona na mesa
│           ├── mirage_client.py          # Visão / reconhecimento facial local (Mirage -> user_id)
│           └── llm_gateway.py            # Roteamento LLM (Ollama local / OpenRouter) com Tool Calling
│
└── apps/
    ├── whatsapp-bot/                     # Frente 1: Mensageria WhatsApp (origem: whatsApp-bot/app/)
    │   ├── webhook/                      # Pipeline 4 camadas (Parser -> Triagem/RBAC -> Handlers -> Responder)
    │   └── evolution/                    # EvolutionClient (v2->v1 fallback, 9º dígito BR, redação de segredos)
    │
    └── desk-bot/                         # Frente 2: Companheiro Físico de Mesa & Telemetria (origem: desk-bot/)
        ├── iot/                          # Firmware ESP32/ESP32-S3 + Display ILI9341 + Touch + Áudio I2S + Câmera
        │                                 # (preserva integralmente os módulos de desk-bot/deskbot/)
        ├── server/                       # Cérebro biológico/circadiano + Bridge MQTT/Socket com packages/core/
        │                                 # (preserva deskbot-server/cerebro.py e pacote deskbot_server/)
        └── pc-agent/                     # Agente Windows/Linux monitorando atividade -> desk/pc/<nome>/activity
                                          # (preserva deskbot-pc/agent_pc.py e pacote deskbot_pc/)
```

---

### 1.2. Responsabilidades por Camada e Mapeamento do Legado

#### A. `packages/core/` — Cérebro Central no Homelab

1. **Identidade Unificada (`user_id`) & RBAC (`identity/`)**
   - Evolui o schema atual de `app/db/models.py` (`User`, `Role`, `Permission`, `role_permissions` em PostgreSQL) e `app/core/crypto.py`:
     - Mantém criptografia reversível via **Fernet** (AES-128-CBC + HMAC-SHA256) para `remote_jid` na coluna `senha`, busca indexada `O(1)` via `HMAC-SHA256` determinístico (`remote_jid_hash`) e verificação em tempo constante da senha de cadastro (`verify_registration_password` com `hmac.compare_digest`).
     - Introduz a tabela **`user_identities`** vinculando múltiplos identificadores de frente a um **único `user_id` canônico**:
       - `whatsapp_jid_hash` (WhatsApp via Evolution API)
       - `mirage_face_id` (identidade biométrica facial resolvida pelo **Mirage** na mesa)
       - `deskbot_device_id` (dispositivo ESP32/touch associado)
       - `web_subject` (sessões das APIs `/v1` e `/ws`)
   - Preserva e expande as permissões RBAC de `app/db/seed.py`:
     - Existentes: `cmd:help`, `cmd:status_windows`, `cmd:wake_windows`, `cmd:shutdown_windows`, `cmd:restart_windows`, `agent:chat`.
     - Expandidas no monorepo: `cmd:control_pc` (genérico multi-máquina via `config/computers.yaml`) e `prefs:broadcast` (gerenciamento de opt-out de canais).

2. **Motor de Persona Única (`persona/`)**
   - Carrega `config/persona.yaml` garantindo que o **C3PO** responda com a mesma personalidade, tom e memória tanto pelo WhatsApp quanto por voz/tela no DeskBot.
   - Injeta dinamicamente o **Contexto Situacional em Tempo Real** no prompt do agente: estado consolidado dos PCs (`GAMING`, `CODING`, `MEDIA`, `IDLE`, `AWAY`, `OFFLINE`), fase circadiana ativa (`madrugada`, `manha`, `slump_tarde`, `tarde_noite`, `pre_sono`), nível de energia/humor do DeskBot, clima local e fatos aprendidos do usuário.

3. **Memória Multicamada & Aprendizado Contínuo da Rotina (`memory/`)**
   - **Memória de Curto Prazo (Redis por `user_id`):**
     - Evolui a chave atual `finance_bot:history:{jid}` (`MAX_MESSAGES = 20`, `TTL_SECONDS = 86400` em `app/core/memory.py`) para:
       - `c3po:memory:short:{user_id}`: histórico unificado de turnos (`role`, `content`, `source_front`, `modality`, `timestamp`), permitindo iniciar um diálogo na mesa por voz/touch e continuá-lo imediatamente no WhatsApp sem perda de contexto.
       - `c3po:context:state:{user_id}`: snapshot vivo da atividade nos PCs, última expressão facial, presença na mesa e humor do DeskBot.
   - **Memória Episódica & Rotina Diária ("Treinamento" Contínuo sobre o Usuário):**
     - Unifica a telemetria biológica/operacional hoje gravada em CSV por `deskbot_server/infrastructure/telemetry.py` (`hora, pc, energia, tedio, felicidade, expressao, fase`) com os episódios conversacionais das frentes.
     - Persiste episódios diários em banco relacional + vetorial (PostgreSQL + `pgvector` / ChromaDB com embeddings locais no Homelab), permitindo buscas semânticas sobre dias anteriores, hábitos de trabalho e preferências.
   - **Consolidação Noturna (*Sleep Consolidation* às 03:00) & Defesa Cognitiva:**
     - Um job diário na madrugada analisa os logs consolidados do dia via LLM local (Ollama) para extrair padrões de rotina (ex.: horários de *deep work* em código no `cachyos`, sessões noturnas de jogo no `windows`, queda de energia pós-almoço, frequência de pausas e hábitos financeiros), atualizando o **Perfil Semântico** do `user_id`.
     - **Defesa contra *Indirect Prompt Injection*:** como títulos de janelas e processos capturados nos PCs são dados não confiáveis, a ingestão aplica (1) sanitização regex removendo delimitadores/escapes (`<|im_start|>`, `[INST]`, ANSI), (2) encapsulamento estrito em tags `<untrusted_daily_log>` e (3) validação rígida de saída com JSON Schema / Pydantic antes de gravar qualquer fato aprendido.

4. **Broadcast Dispatcher com Opt-Out por Frente (`broadcast/`)**
   - Ponto único de saída para mensagens proativas (disparos do `scheduler`, alertas de dispositivos, notificações assíncronas e eco entre frentes).
   - Consulta as preferências do `user_id` para decidir em quais frentes entregar (`whatsapp`, `desk-bot`, `ws`), respeitando **opt-out global por frente (`excluded_fronts`)**, **exclusões por categoria de evento** e **supressão contextual** (ex.: não acionar síntese de voz TTS na mesa quando o usuário estiver em `GAMING` ou em horário de `madrugada`, redirecionando silenciosamente ou respeitando o opt-out configurado).

5. **Skills Compartilhadas (`skills/`)**
   - **`scheduler`** *(origem: `app/modules/scheduler/`)*: Validação Pydantic v2 de expressões Cron Unix de 5 campos via APScheduler (`CronScheduler`), timezone IANA (`America/Sao_Paulo`), interpolação segura de `{dia_semana}`, `{data}`, `{hora}` e `delay_seconds`. Em vez de chamar diretamente o client do WhatsApp, publica o evento agendado no **Broadcast Dispatcher**.
   - **`devices_control`** *(origem: `app/modules/devices_control/`)*: Wake-on-LAN (Magic Packet UDP de 102 bytes via `wakeonlan` com MAC canônico `XX-XX-XX-XX-XX-XX`) e execução remota SSH via `paramiko` em `asyncio.to_thread` com decodificação `utf-8`/`cp850` e mascaramento `***REDACTED***`. Evolui de variáveis exclusivas `WIN_MNZ_*` para consultar o inventário multi-máquina em `config/computers.yaml` (`windows` e `cachyos`), cruzando o status SSH com a telemetria em tempo real vinda do MQTT (`desk/pc/<nome>/activity`).
   - **`jobs_career`** *(origem: `app/modules/jobs_career/`)*: Domínio completo de carreira (`models`, `profile_service`, `resume_service`, `cv_parser`, `cv_tailor`, `cv_renderer`, `matching`, `skills_taxonomy`, `interview_service`, `sources/`), acessível tanto pelas APIs `/v1` quanto por ferramentas conversacionais da Persona.
   - **`finance`**: Skill planejada para registro e consulta de despesas/receitas a partir de mensagens naturais (conforme especificação inicial de `app/agent/agent.py`).

6. **APIs (`/v1` & `/ws`) e Clientes Edge AI (`edge_ai/`)**
   - **`/v1` (REST FastAPI):** Expõe os domínios `/v1/auth`, `/v1/chat`, `/v1/events` (ingestão normalizada de frentes), `/v1/preferences/broadcast` (gestão de opt-out), `/v1/system`, `/v1/profile`, `/v1/jobs`, `/v1/resumes`, `/v1/applications`.
   - **`/ws` (WebSocket / Socket Gateway):** Canal `/ws/chat` para sessões textuais/eventos em tempo real e canal `/ws/audio` (e gateway TCP Socket de baixa latência) para streaming full-duplex de áudio entre o `apps/desk-bot/` e o Core.
   - **Modelos de Borda no Homelab (`edge_ai/`):**
     - **Whisper:** Transcrição local (STT) para áudio capturado no microfone do DeskBot e notas de voz recebidas no WhatsApp.
     - **TTS Local:** Síntese de voz neural local (ex.: Piper / Kokoro) retornando áudio PCM/WAV para reprodução no speaker I2S do DeskBot, complementando os sons procedurais do robô.
     - **Mirage:** Serviço de visão computacional/reconhecimento facial rodando no Server Homelab; recebe frames/embeddings de captura da câmera da mesa e resolve o `user_id` ativo + estado de atenção/cansaço sem enviar vídeo bruto para fora da rede local.

---

#### B. `apps/whatsapp-bot/` — Frente 1: Evolution API Webhook & Client

- **Adaptador de Entrada (`webhook/`):** Preserva a arquitetura em 4 camadas de `app/api/webhook/`:
  1. `EvolutionWebhookParser`: normaliza payloads da Evolution API em `WebhookEvent`.
  2. `WebhookTriageEngine`: filtra eventos não tratados, `fromMe=True`, mensagens vazias, valida `/registrar <senha> <nome>` e verifica permissões RBAC (`user_has_permission`).
  3. Handlers (`RegisterHandler`, `UnauthorizedHandler`, `CommandHandler`, `AgentHandler`): delegam comandos de infraestrutura (`devices_control`), ações e turnos conversacionais para `packages/core/` via contrato `NormalizedEvent`.
  4. `WebhookResponder`: aplica resposta HTTP e despacha mensagens pelo `EvolutionClient`.
- **Adaptador de Saída (`evolution/client.py`):** Preserva `send_text` (assíncrono via `httpx.AsyncClient`) e `send_text_sync` (síncrono via `httpx.Client`), fallback transparente de payload Evolution v2 (`{"number", "text"}`) para v1 (`{"textMessage": {"text"}, "options"}`) em HTTP 400, resolução automática do 9º dígito brasileiro (DDI 55), sanitização contra injeção (`\r`, `\n`, `\0`) e redação de `apikey` (`***REDACTED***`). Atua como o transportador oficial da frente `"whatsapp"` no Broadcast Dispatcher.

---

#### C. `apps/desk-bot/` — Frente 2: Ecossistema Físico de Mesa (3 Códigos Reais Preservados)

Preserva integralmente a divisão modular existente em `/home/arthurmnz/code/desk-bot`:

1. **`apps/desk-bot/iot/`** *(código real atual: `desk-bot/deskbot/`)*
   - **Plataforma atual:** ESP32 + Display TFT **ILI9341** (320×240, sprite de olhos 320×140 em `SW=320`, `SH=140`, `SY=50`), bibliotecas `TFT_eSPI`, `PubSubClient` e `ArduinoJson` (`platformio.ini` / `deskbot.ino`).
   - **Pinagem SPI atual (`User_Setup.h` / `README.md`):** `CS=GPIO 15`, `RESET=GPIO 4`, `DC=GPIO 2`, `MOSI=GPIO 23`, `SCK=GPIO 18`, `VCC/LED=3V3` (pino `GPIO 5` intencionalmente livre para Touch CS).
   - **Expressões e Camada "Viva" (`expressions.h/.cpp`, `animation.h/.cpp`, `display_renderer.h/.cpp`, `network_manager.h/.cpp`):**
     - 10 expressões em RGB565 (`C565`): `neutro`, `feliz`, `jogando`, `codando`, `sonolento`, `dormindo`, `curioso`, `surpreso`, `entediado` e `offline` (ativada autonomamente pelo ESP32 após 90s sem pacotes do servidor).
     - Máquina de estados visual de **3 modos**: `MODE_EYES = 0` (olhos animados a 30 fps com piscar simples/duplo, olhar aleatório e respiração de ~2,5%), `MODE_WEATHER = 1` (clima + relógio) e `MODE_PC_STATUS = 2` (estado do PC + energia + fase circadiana), com retorno automático para `MODE_EYES` após `DASHBOARD_TIMEOUT_MS = 30000` (30s).
   - **Expansão Multimodal (Sensores, Voz e Visão):**
     - **Touch:** Controlador resistivo SPI XPT2046 (`GPIO 5`) e/ou toques capacitivos na carcaça (`GPIO 32` / `GPIO 33`) publicando em `desk/bot/touch` (debounce 40ms, rate-limit 250ms).
     - **Áudio I2S (Microfone INMP441 + Amplificador MAX98357A):** No ESP32 WROOM-32, os pinos GPIO 34–39 são *input-only*; portanto o microfone e o speaker compartilham os clocks Master gerados pelo ESP32 (`BCLK=GPIO 27`, `LRC/WS=GPIO 14`), com saída `DIN=GPIO 12` e entrada de dados do microfone em `GPIO 35` ou `GPIO 36`, alimentando stream de voz via **Socket / WebSocket** após *wake word* local (TinyML).
     - **Câmera / Visão:** Upgrade recomendado para **ESP32-S3** (com câmera `OV2640`/`OV5640` em PSRAM ou câmera dedicada na mesa), enviando capturas pontuais por evento de presença/wake-word para inferência local no **Mirage** no Homelab (sem exposição de streaming RTSP/MJPEG na LAN).

2. **`apps/desk-bot/server/`** *(código real atual: `desk-bot/deskbot-server/cerebro.py` e pacote `deskbot_server/`)*
   - **Motor Biológico e Afetivo (`core/`):**
     - `circadian.py`: Calcula `fator_circadiano(hora, minuto)` em 5 fases contínuas (`madrugada`, `manha`, `slump_tarde`, `tarde_noite`, `pre_sono`), modulando `teto_energia` (0.35 a 1.0), `taxa_drenagem`, `taxa_recuperacao`, `tempo_para_dormir` e `limiar_tedio`.
     - `humor.py`: Classe `Cerebro` (thread-safe com `threading.RLock`, limite `MAX_PCS = 16`) que consolida múltiplos PCs na prioridade `GAMING > CODING > MEDIA > IDLE > AWAY > OFFLINE`, atualiza `energia`, `tedio` e `felicidade` a cada segundo (`tick`), e dispara reações temporárias (`surpreso` por 6s entre 01h–05h, `feliz` por 8s no despertar matinal 06h–12h, `curioso` por 2,5s em novas atividades).
     - `decision.py`: `escolher_expressao()` resolvendo eventos temporários, ausência, fadiga crítica (`energia < 0.20` ou madrugada `< 0.40`) e estado consolidado.
     - `weather.py` (`ServicoClima` via Open-Meteo REST API, cache 15 min, cooldown de falha 5 min) e `time_service.py` (`ServicoTempo` com saudações contextuais).
   - **Infraestrutura & Core Bridge (`infrastructure/`):**
     - `mqtt_client.py`: Cliente `paho-mqtt` (`client_id="deskbot-cerebro"`) assinando `desk/pc/+/activity` e `desk/pc/activity`, publicando `desk/bot/state` (ao mudar e a cada 15s), `desk/bot/time` (15s) e `desk/bot/weather` (60s).
     - `telemetry.py`: Log periódico em `deskbot_log.csv`.
     - **Core Bridge (Integração Monorepo):** Conecta o `desk-bot/server` ao `packages/core/` via API/WebSocket interno, sincronizando o snapshot vivo (`pc`, `energia`, `tedio`, `felicidade`, `fase`, `expr`), encaminhando eventos de toque/presença/voz para a Persona C3PO e aplicando reações faciais/sonoras comandadas pelo Core ou pelo Broadcast Dispatcher.

3. **`apps/desk-bot/pc-agent/`** *(código real atual: `desk-bot/deskbot-pc/agent_pc.py` e pacote `deskbot_pc/`)*
   - Agente leve executado em cada estação de trabalho:
     - **Windows 10 (`platform/windows.py`):** Detecta janela em primeiro plano/tela cheia via Win32 API e tempo sem teclado/mouse (`GetLastInputInfo`, limiar `SEGUNDOS_AUSENTE = 300`). Roda em background no logon via Agendador de Tarefas (`pythonw.exe -m deskbot_pc`).
     - **Linux CachyOS (`platform/linux.py`):** Inspeção de processos e janelas compatível com Wayland/X11 + `psutil`, executado como serviço `systemd --user`.
   - `classifier.py` + `catalogs.py`: Classificação pura e determinística (`GAMING > AWAY/MEDIA > CODING > MEDIA > IDLE`) usando conjuntos específicos de processo por plataforma (`WINDOWS_*` / `LINUX_*`, migrando gradualmente para leitura centralizada de `config/computers.yaml`).
   - `mqtt_client.py`: Conecta com `client_id="deskbot-<nome>"`, registra **MQTT Last Will** (`{"state": "OFFLINE"}`, `retain=True`) e publica em `desk/pc/<nome>/activity` na mudança de estado e a cada 10s.

---

#### D. `config/` — Configuração Centralizada na Raiz

- `config/computers.yaml`: Fonte única de verdade para inventário de máquinas (`windows`, `cachyos`), catálogos de detecção de processos, regras de mapeamento `atividade -> expressão -> contexto` e parâmetros de rede/controle (`WOL`/`SSH`) consumidos por `devices_control`.
- `config/scheduled_messages.json`: Definição dos agendamentos Cron (hoje em `whatsApp-bot/config/scheduled_messages.json`), estendida com `target_user_ids` e `category` para respeitar o opt-out por frente do Broadcast Dispatcher.
- `config/persona.yaml`: Definição canônica da identidade do C3PO, regras de estilo por canal (concisão no WhatsApp, naturalidade falada no TTS da mesa), perfil de voz e diretrizes de segurança/privacidade.

---

## 2. Diagramas de Arquitetura e Fluxos

### 2.1. Arquitetura Geral de Módulos, Containers e Protocolos

```mermaid
flowchart TB
    subgraph Ext["Dispositivos e Frentes Externas"]
        wa_user["Usuario WhatsApp"]
        evo_api["Evolution API (REST & Webhook)"]
        pc_win["PC Windows 10 (pc-agent)"]
        pc_lin["PC Linux CachyOS (pc-agent)"]
        esp32["DeskBot IoT (ESP32 / ESP32-S3: ILI9341, Touch, Mic/Speaker I2S, Camera)"]
    end

    subgraph Homelab["Servidor Homelab (Docker / Umbrel)"]
        mosq["Mosquitto Broker (MQTT 1883)"]
        desk_srv["apps/desk-bot/server (cerebro.py + Core Bridge)"]
        wa_app["apps/whatsapp-bot (Webhook Adapter + EvolutionClient)"]

        subgraph Core["packages/core (Cerebro Central C3PO)"]
            core_api["APIs /v1 REST e /ws Socket Gateway (FastAPI)"]
            core_id["Identity & RBAC (user_id + Fernet/HMAC)"]
            core_persona["Persona Engine (config/persona.yaml)"]
            core_mem["Memory Manager (Redis Curto Prazo + Episodica/Rotina)"]
            core_bcast["Broadcast Dispatcher (Opt-Out por Frente)"]
            core_skills["Shared Skills (scheduler, devices_control, jobs_career)"]
        end

        subgraph EdgeAI["Edge AI Local (Modelos no Homelab)"]
            whisper["Whisper (STT Local)"]
            tts["TTS Local (Voz C3PO)"]
            mirage["Mirage (Reconhecimento Facial -> user_id)"]
            llm["LLM Gateway (Ollama Local / OpenRouter)"]
        end

        subgraph Data["Persistencia & Config"]
            redis[("Redis (Historico Curto Prazo & Contexto Vivo)")]
            pg[("PostgreSQL + Vector Store (Users, RBAC, Prefs, Episodios)")]
            cfg["config/ (computers.yaml, persona.yaml, scheduled_messages.json)"]
        end
    end

    wa_user <-->|"Mensagens WhatsApp"| evo_api
    evo_api <-->|"HTTP POST /webhook & REST"| wa_app
    wa_app <-->|"NormalizedEvent / Response"| core_api

    pc_win -->|"MQTT desk/pc/windows/activity"| mosq
    pc_lin -->|"MQTT desk/pc/cachyos/activity"| mosq
    core_skills -->|"WOL Magic Packet (UDP 9) & SSH (TCP 22)"| pc_win
    core_skills -->|"WOL Magic Packet (UDP 9) & SSH (TCP 22)"| pc_lin

    esp32 <-->|"MQTT (state, weather, time, mode, touch)"| mosq
    esp32 <-->|"Socket / WebSocket /ws/audio (Streaming Voz PCM/Opus)"| core_api
    esp32 -->|"Socket /ws/vision (Frames / Embeddings por Evento)"| core_api

    mosq <-->|"Pub/Sub MQTT"| desk_srv
    desk_srv <-->|"HTTP/WS Core Bridge"| core_api

    core_api --> core_id
    core_api --> core_persona
    core_persona --> core_mem
    core_persona --> core_skills
    core_persona --> core_bcast

    core_bcast -->|"Frente whatsapp (se habilitada)"| wa_app
    core_bcast -->|"Frente desk-bot (TTS + Expressao)"| desk_srv
    core_bcast -->|"Frente web /ws"| core_api

    core_api <-->|"Audio STT"| whisper
    core_bcast <-->|"Sintese Voz"| tts
    core_id <-->|"Face ID -> user_id"| mirage
    core_persona <-->|"Inferencia & Tool Calling"| llm

    core_mem <--> redis
    core_mem <--> pg
    core_id <--> pg
    core_bcast <--> pg
    core_persona -.-> cfg
    core_skills -.-> cfg
```

---

### 2.2. Diagrama de Sequência — PCs, Mesa Multimodal, Broadcast Opt-Out e Continuidade WhatsApp

```mermaid
sequenceDiagram
    autonumber
    participant PC as "PCs (pc-agent Win/CachyOS)"
    participant MQTT as "Mosquitto MQTT"
    participant DBSrv as "desk-bot/server (cerebro.py)"
    participant ESP as "desk-bot/iot (ESP32 + ILI9341)"
    participant Edge as "Homelab Edge AI (Whisper, TTS, Mirage)"
    participant Core as "packages/core (Persona + Memory + Broadcast)"
    participant WA as "apps/whatsapp-bot + Evolution API"

    Note over PC,Core: "(a) Atividade nos PCs -> Expressao no ESP32 + Contexto da Persona"
    PC->>MQTT: "PUBLISH desk/pc/cachyos/activity {state: CODING}"
    MQTT->>DBSrv: "Entrega evento de atividade"
    DBSrv->>DBSrv: "Consolida PCs (GAMING > CODING > MEDIA > IDLE > AWAY > OFFLINE) e calcula humor/circadiano"
    DBSrv->>MQTT: "PUBLISH desk/bot/state {expr: codando, energy: 0.78, phase: tarde_noite}"
    MQTT->>ESP: "Atualiza olhos para expressao codando"
    DBSrv->>Core: "Sync contexto situacional (c3po:context:state:{user_id})"

    Note over ESP,WA: "(b) Interacao Touch/Voz/Visao na Mesa -> Mesma Persona -> Broadcast Configuravel (Opt-Out)"
    ESP->>MQTT: "PUBLISH desk/bot/touch {event: tap, x: 160, y: 115}"
    ESP->>Core: "Abre stream /ws/vision + /ws/audio (wake word + frame + voz PCM)"
    Core->>Edge: "Mirage identifica rosto -> resolve user_id canonico"
    Core->>Edge: "Whisper transcreve audio -> texto do usuario"
    Core->>Core: "Carrega Redis c3po:memory:short:{user_id} + contexto CODING + persona.yaml"
    Core->>Core: "LLM gera resposta unica da Persona e salva turno no Redis"
    Core->>Edge: "TTS Local sintetiza audio da resposta"
    Core->>ESP: "Envia audio TTS via /ws/audio + comando expr feliz via Bridge/MQTT"
    Core->>Core: "Broadcast Dispatcher avalia prefs (default_fronts vs excluded_fronts)"
    alt "Frente whatsapp NAO esta em opt-out para a categoria"
        Core->>WA: "Despacha resumo/link acionavel para whatsapp"
    else "Usuario configurou opt-out de whatsapp para interacoes locais"
        Core->>Core: "Suprime envio ao WhatsApp (opt-out respeitado)"
    end

    Note over PC,Core: "(c) Continuidade da Conversa no WhatsApp + Aprendizado Diario"
    WA->>Core: "POST /webhook (messages.upsert) -> valida remote_jid_hash -> mesmo user_id"
    Core->>Core: "Le Redis c3po:memory:short:{user_id} (inclui turno recem-falado na mesa)"
    Core->>WA: "Responde mantendo continuidade natural via EvolutionClient"
    Core->>Core: "Registra episodio na Memoria Episodica + Sleep Consolidation (03:00) atualiza rotina"
```

---

## 3. Contratos Reais de Comunicação e Schemas

### 3.1. Tópicos MQTT Reais Observados em `desk-bot` e Expansões

#### Tabela Consolidada de Tópicos

| Tópico | Publicador | Assinantes | Retain | Frequência / Gatilho | Função e Contrato |
|---|---|---|---|---|---|
| `desk/pc/<nome>/activity` | `pc-agent` (`windows`, `cachyos`) | `desk-bot/server` (`desk/pc/+/activity` e legado `desk/pc/activity`) | `true` | Ao mudar de estado e a cada `10s`; Last Will `OFFLINE` | Estado detectado do PC (`GAMING`, `CODING`, `MEDIA`, `IDLE`, `AWAY`, `OFFLINE`) |
| `desk/bot/state` | `desk-bot/server` | `desk-bot/iot` (ESP32), `Core Bridge` | `true` | Ao mudar expressão e heartbeat a cada `15s` | Expressão alvo, nível de energia (`0.0–1.0`) e fase circadiana |
| `desk/bot/weather` | `desk-bot/server` | `desk-bot/iot` (ESP32) | `true` | Publicado a cada `60s` (cache Open-Meteo de `900s`) | Clima atual (`temp`, `apparent_temp`, `humidity`, `condition`, `city`, etc.) |
| `desk/bot/time` | `desk-bot/server` | `desk-bot/iot` (ESP32) | `true` | Publicado a cada `15s` | Horário, data formatada, período do dia e saudação contextual |
| `desk/bot/mode` | `desk-bot/server` / Core / Usuário | `desk-bot/iot` (ESP32) | `false` | Sob demanda (cooldown `500ms` no ESP32) | Alterna tela entre `MODE_EYES (0)`, `MODE_WEATHER (1)` e `MODE_PC_STATUS (2)` |
| `desk/bot/touch` *(expansão)* | `desk-bot/iot` (ESP32) | `desk-bot/server` / Core | `false` | Evento tátil (debounce `40ms`, rate-limit `250ms`) | Eventos `tap`, `long_press`, `mode_change` |
| `desk/bot/presence` *(expansão)* | `desk-bot/iot` (mmWave/ToF) | `desk-bot/server` / Core | `false` | Mudança de presença / gesto | Presença estática na mesa (`mmwave_present`, `distance_cm`, `gesture`) |
| `desk/bot/motion` *(expansão)* | `desk-bot/iot` (IMU MPU6050) | `desk-bot/server` / Core | `false` | Movimento físico do chassi | Eventos `on_desk`, `picked_up`, `shaken`, `tilted` |
| `desk/bot/audio/play` *(expansão)* | `desk-bot/server` / Core | `desk-bot/iot` (ESP32 I2S) | `false` | Reação sonora procedural | Instrução de efeito sonoro (`happy_chirp`, `purr`, `sleep_sigh`, etc.) |

#### Regra Real de Prioridade Multi-PC (`deskbot_server/core/humor.py`)

O `Cerebro` mantém um dicionário `self.pcs` (até `MAX_PCS = 16`) e consolida o estado ativo escolhendo sempre o estado de **maior prioridade** (`min` pelo índice em `ORDEM_PRIORIDADE`):

```text
GAMING (0) > CODING (1) > MEDIA (2) > IDLE (3) > AWAY (4) > OFFLINE (5)
```

> Exemplo real: se `windows` reporta `GAMING` e `cachyos` reporta `CODING`, o estado consolidado é `GAMING`. Se ambos reportam `AWAY` ou `OFFLINE`, o usuário é tratado como ausente.

#### Payloads JSON Reais dos Tópicos MQTT

1. **`desk/pc/windows/activity` e `desk/pc/cachyos/activity`**
   ```json
   {
     "state": "CODING"
   }
   ```
   *(Last Will configurado no `AgenteMQTT`: `{"state": "OFFLINE"}` com `retain=True`)*

2. **`desk/bot/state`**
   ```json
   {
     "expr": "jogando",
     "energy": 0.74,
     "phase": "tarde_noite"
   }
   ```
   - **Valores válidos de `expr` no firmware (`expressions.cpp`):** `neutro`, `feliz`, `jogando`, `codando`, `sonolento`, `dormindo`, `curioso`, `surpreso`, `entediado`, `offline` *(fallback local no ESP32 após 90s sem heartbeat)*.
   - **Valores válidos de `phase` (`circadian.py`):** `madrugada`, `manha`, `slump_tarde`, `tarde_noite`, `pre_sono`.

3. **`desk/bot/weather`**
   ```json
   {
     "temp": 24.2,
     "apparent_temp": 25.0,
     "humidity": 65,
     "condition": "Predom. ensolarado",
     "weather_code": 1,
     "is_day": 1,
     "precipitation": 0.0,
     "wind_speed": 12.0,
     "city": "São Paulo",
     "updated_at": "14:35",
     "online": true
   }
   ```

4. **`desk/bot/time`**
   ```json
   {
     "time": "14:35",
     "date": "13/11/2026",
     "date_display": "13 Nov 2026",
     "day_of_week": "Sexta-feira",
     "period": "tarde",
     "greeting": "Tarde focada no código!"
   }
   ```

5. **`desk/bot/mode`** *(aceita texto plano `"eyes"`/`"olhos"`/`"0"`, `"weather"`/`"clima"`/`"1"`, `"pc"`/`"status"`/`"2"` ou JSON)*
   ```json
   {
     "mode": "weather"
   }
   ```

#### Canal de Baixa Latência para Voz & Visão (`/ws/audio` & `/ws/vision` ou TCP Socket)

Para streaming de áudio em tempo real (sem sobrecarregar o broker MQTT com frames binários):
- **Transporte:** WebSocket binário/JSON (`ws://<homelab>:5000/ws/audio`) ou TCP Socket local autenticado por token de dispositivo.
- **Formato de áudio:** PCM 16-bit signed little-endian, `16000 Hz`, mono (ou frames Opus) em chunks de 20–40 ms.
- **Mensagens de controle (JSON):**
  - `desk-bot -> Core`: `{"type": "session.start", "device_id": "deskbot-01", "sample_rate": 16000, "mirage_frame_b64": "..."}`
  - `Core -> Edge AI (Mirage)`: resolve `mirage_face_id -> user_id` e retorna `{"type": "vision.mirage_match", "user_id": 1, "confidence": 0.96}`
  - `Core -> Edge AI (Whisper)`: transcreve stream e emite `{"type": "stt.final", "text": "C3PO, qual o status do meu PC Windows?"}`
  - `Core -> desk-bot`: `{"type": "tts.start", "expr": "feliz", "sample_rate": 22050}` seguido pelos frames binários PCM do **TTS Local** e `{"type": "tts.end"}`.

---

### 3.2. Contrato de Evento Normalizado (`NormalizedEvent` & `CoreActionResponse`)

Toda frente (`whatsapp`, `desk-bot`, `scheduler`, `web`) comunica-se com `packages/core/` através de um envelope único, garantindo que a Persona e as Skills não dependam de detalhes do WhatsApp ou do ESP32.

```json
{
  "event_id": "0193a8c4-7b12-7000-8a11-000000000001",
  "timestamp": "2026-12-07T19:30:00Z",
  "source_front": "desk-bot",
  "modality": "voice",
  "identity": {
    "channel_type": "mirage_face_id",
    "channel_identifier": "face_arthur_v1",
    "resolved_user_id": 1
  },
  "payload": {
    "text": "Salva na memória que amanhã vou revisar o PR cedo e me lembra no WhatsApp.",
    "command": null,
    "args": {},
    "attachments": []
  },
  "context_snapshot": {
    "consolidated_pc_state": "CODING",
    "active_pcs": {
      "cachyos": "CODING",
      "windows": "OFFLINE"
    },
    "deskbot": {
      "expr": "codando",
      "energy": 0.78,
      "tedio": 0.12,
      "felicidade": 0.65,
      "circadian_phase": "tarde_noite"
    }
  }
}
```

**Resposta Unificada do Core (`CoreActionResponse`):**

```json
{
  "event_id": "0193a8c4-7b12-7000-8a11-000000000001",
  "user_id": 1,
  "reply_text": "Anotado, Arthur! Registrei o lembrete para amanhã cedo e vou enviar no seu WhatsApp.",
  "deskbot_directive": {
    "expr": "feliz",
    "duration_s": 4.0,
    "tts_audio_url": "/ws/audio/stream/0193a8c4",
    "sound_effect": "nod_beep"
  },
  "broadcast": {
    "category": "cross_front_echo",
    "requested_fronts": ["desk-bot", "whatsapp"],
    "delivered_fronts": ["desk-bot", "whatsapp"],
    "suppressed_fronts": {}
  }
}
```

---

### 3.3. Modelo de Preferências de Broadcast (Opt-Out por Frente)

Cada `user_id` possui um registro persistido em PostgreSQL (`user_broadcast_preferences`) que controla como o **Broadcast Dispatcher** distribui mensagens proativas, lembretes do `scheduler` e confirmações cruzadas.

```json
{
  "user_id": 1,
  "default_fronts": ["whatsapp", "desk-bot"],
  "excluded_fronts": [],
  "category_overrides": {
    "cron_reminders": {
      "excluded_fronts": ["desk-bot"]
    },
    "proactive_habit_nudges": {
      "excluded_fronts": ["whatsapp"]
    },
    "device_alerts": {
      "excluded_fronts": []
    },
    "cross_front_echo": {
      "excluded_fronts": []
    }
  },
  "contextual_suppression": {
    "desk_bot_mute_tts_on_pc_states": ["GAMING"],
    "desk_bot_quiet_phases": ["madrugada"],
    "fallback_when_desk_muted": "visual_only"
  }
}
```

**Ordem de Resolução Determinística no `BroadcastDispatcher`:**
1. **Opt-out Global da Frente:** Se a frente estiver em `excluded_fronts` do `user_id`, é imediatamente descartada (ex.: usuário desabilitou `desk-bot` ou `whatsapp` globalmente).
2. **Opt-out por Categoria:** Remove qualquer frente listada em `category_overrides[category].excluded_fronts`.
3. **Supressão Contextual / Quiet Hours:** Se a frente alvo for `desk-bot` e o PC consolidado estiver em `GAMING` ou na fase `madrugada`, o TTS falado é suprimido (`visual_only` na tela TFT ou redirecionado conforme política).
4. **Despacho aos Adaptadores:** Entrega simultânea nas frentes restantes (`EvolutionClient` para `whatsapp`, `Core Bridge` / `/ws/audio` para `desk-bot`).

---

### 3.4. Schema Proposto para `config/computers.yaml`

Centraliza o inventário das máquinas (substituindo a dispersão entre `deskbot_pc/catalogs.py` e variáveis isoladas `WIN_MNZ_*` em `devices_control/config.py`). **Regra de segurança:** senhas, IPs privados sensíveis e endereços MAC nunca ficam em texto plano no arquivo versionado; o YAML referencia os nomes das variáveis de ambiente (`*_env`).

```yaml
version: 1

activity_priority:
  - GAMING
  - CODING
  - MEDIA
  - IDLE
  - AWAY
  - OFFLINE

activity_rules:
  GAMING:
    expression: jogando
    led_color: "#FF2828"
    persona_hint: "Usuário em sessão de jogo; evitar interrupções longas e mutar TTS proativo."
  CODING:
    expression: codando
    led_color: "#00E65A"
    persona_hint: "Usuário em foco de programação; respostas objetivas e técnicas."
  MEDIA:
    expression: feliz
    led_color: "#FFDC00"
    persona_hint: "Usuário consumindo mídia/música."
  IDLE:
    expression: neutro
    led_color: "#00DCFF"
    persona_hint: "PC ligado sem atividade classificada."
  AWAY:
    expression: entediado
    led_color: "#7896BE"
    persona_hint: "Usuário ausente da estação."
  OFFLINE:
    expression: dormindo
    led_color: "#5A46A0"
    persona_hint: "Computador desligado ou desconectado."

computers:
  windows:
    display_name: "PC Windows 10"
    os: windows
    owner_user_id: 1
    monitor_position: center
    mqtt:
      topic: "desk/pc/windows/activity"
      client_id: "deskbot-windows"
      publish_interval_seconds: 10
      idle_away_seconds: 300
    catalogs:
      gaming: [] # Detectado também por janela em tela cheia fora de not_gaming
      coding:
        - "code.exe"
        - "cursor.exe"
        - "devenv.exe"
        - "pycharm64.exe"
        - "idea64.exe"
        - "nvim.exe"
        - "arduino ide.exe"
      media:
        - "spotify.exe"
        - "vlc.exe"
        - "mpv.exe"
      not_gaming:
        - "explorer.exe"
        - "chrome.exe"
        - "firefox.exe"
        - "msedge.exe"
        - "brave.exe"
        - "vlc.exe"
        - "mpv.exe"
        - "code.exe"
        - "cursor.exe"
        - "applicationframehost.exe"
        - "searchhost.exe"
        - "lockapp.exe"
        - "logonui.exe"
    control:
      ip_env: "WIN_MNZ_IP"
      wol:
        enabled: true
        mac_env: "WIN_MNZ_MAC"
        broadcast_env: "WIN_MNZ_BROADCAST"
        port_env: "WIN_MNZ_WOL_PORT"
      ssh:
        enabled: true
        port_env: "WIN_MNZ_PORT"
        user_env: "WIN_MNZ_USER"
        password_env: "WIN_MNZ_PASSWORD"
        timeout_env: "WIN_MNZ_TIMEOUT"
        commands:
          status: "hostname"
          shutdown: "shutdown /s /f /t 0"
          restart: "shutdown /r /f /t 0"

  cachyos:
    display_name: "PC Linux CachyOS"
    os: linux
    owner_user_id: 1
    monitor_position: left
    mqtt:
      topic: "desk/pc/cachyos/activity"
      client_id: "deskbot-cachyos"
      publish_interval_seconds: 10
      idle_away_seconds: 300
    catalogs:
      gaming:
        - "gamescope"
        - "reaper"
        - "lutris-wrapper"
      coding:
        - "code"
        - "nvim"
        - "vim"
        - "arduino-ide"
        - "idea"
        - "pycharm"
        - "zed"
      media:
        - "spotify"
        - "mpv"
        - "vlc"
      not_gaming: []
    control:
      ip_env: "CACHYOS_IP"
      wol:
        enabled: true
        mac_env: "CACHYOS_MAC"
        broadcast_env: "CACHYOS_BROADCAST"
        port_env: "CACHYOS_WOL_PORT"
      ssh:
        enabled: true
        port_env: "CACHYOS_SSH_PORT"
        user_env: "CACHYOS_SSH_USER"
        key_path_env: "CACHYOS_SSH_KEY_PATH"
        timeout_seconds: 5.0
        commands:
          status: "hostname"
          shutdown: "systemctl poweroff"
          restart: "systemctl reboot"
```

---

## 4. Roadmap Incremental de Evolução

A migração segue entregas incrementais com **compatibilidade retroativa** para manter WhatsApp e DeskBot operacionais durante toda a transição.

| Fase | Objetivo Principal | Entregáveis Técnicos | Critérios de Aceite |
|---|---|---|---|
| **Fase 1: Fundação do Monorepo & Config Centralizada** | Consolidar estrutura física e configurações compartilhadas sem quebrar execução atual. | • Organização em `packages/core/`, `apps/whatsapp-bot/` e `apps/desk-bot/{iot,server,pc-agent}`.<br>• Criação de `config/computers.yaml`, `config/persona.yaml` e consolidação de `config/scheduled_messages.json`.<br>• Stack Docker unificada no Homelab (`Core`, `Redis`, `PostgreSQL`, `Mosquitto` com autenticação e ACLs por cliente).<br>• Refatoração de `devices_control` e `pc-agent` para ler `config/computers.yaml`. | • Suíte de testes de `whatsapp-bot` e `desk-bot` passando.<br>• `/ligar-win`, `/status-win` e controle do `cachyos` funcionando via inventário YAML.<br>• Mosquitto operando com `allow_anonymous false` e ACLs isolando `pc-agent` de tópicos de atuadores. |
| **Fase 2: Identidade Unificada (`user_id`), Memória Compartilhada, Aprendizado Diário & Broadcast Opt-Out** | Unificar Persona, histórico e rotina sob `user_id`, habilitando continuidade entre frentes. | • Tabela `user_identities` unificando JID criptografado (Fernet + HMAC-SHA256) e dispositivos locais.<br>• Migração do Redis para `c3po:memory:short:{user_id}` e `c3po:context:state:{user_id}`.<br>• **Core Bridge** no `desk-bot/server` injetando estado dos PCs e ciclo circadiano na Persona C3PO.<br>• **Broadcast Dispatcher** com tabela `user_broadcast_preferences` (opt-out por frente e supressão em `GAMING`/madrugada).<br>• **Memória Episódica** (PostgreSQL/Vector Store) + job **Sleep Consolidation (03:00)** com sanitização regex, tags `<untrusted_daily_log>` e validação Pydantic. | • Mensagem enviada pelo DeskBot ou API `/v1` é continuada no WhatsApp usando o mesmo histórico no Redis.<br>• Opt-out de uma frente em `user_broadcast_preferences` impede entrega de lembretes nela.<br>• Consolidação noturna gera resumo diário de rotina sem falhas de validação e protegido contra *Prompt Injection*. |
| **Fase 3: Voz em Tempo Real (Socket + Whisper + TTS Local) & Visão Computacional (Mirage)** | Dotar a mesa de audição, fala e reconhecimento facial local 100% no Homelab. | • Evolução do firmware `apps/desk-bot/iot`: Touch XPT2046 (`GPIO 5`) / capacitivo (`GPIO 32/33`), áudio I2S (`INMP441` + `MAX98357A` com clocks Master `BCLK=GPIO 27`, `WS=GPIO 14`, `DIN=GPIO 12`, `SD=GPIO 35/36`) e câmera (`ESP32-S3`).<br>• Gateway `/ws/audio` e `/ws/vision` no `packages/core/` integrado ao **Whisper** (STT local) e **TTS Local**.<br>• Integração do **Mirage** no Homelab mapeando rosto na mesa diretamente para `user_id` (sem expor vídeo bruto na LAN).<br>• Refinamento da proatividade com *Contextual Bandits* baseado em feedback implícito. | • Usuário senta à mesa -> **Mirage** identifica `user_id` -> DeskBot reage com saudação e contexto real.<br>• Conversa por voz na mesa via **Whisper + TTS** compartilha o mesmo histórico imediatamente acessível no WhatsApp.<br>• Latência fim-a-fim de voz na LAN fluida e zero vazamento de áudio contínuo ou vídeo bruto. |
