# `apps/desk-bot/iot/` — Firmware ESP32 + Display ILI9341

Espaço reservado para o firmware Arduino / PlatformIO atualmente em `/home/arthurmnz/code/desk-bot/deskbot/`.

## Escopo do Componente
- Sketch `deskbot.ino`, `platformio.ini`, `User_Setup.h`, `config.h`.
- Renderização de expressões (`expressions.*`, `display_renderer.*`, `animation.*`) e comunicação Wi-Fi/MQTT (`network_manager.*`).
- Tópicos MQTT consumidos/publicados: `desk/bot/state`, `desk/bot/weather`, `desk/bot/time`, `desk/bot/mode`.

## Segurança
- Nunca versione `secrets.h`. Utilize apenas `secrets.h.example` como modelo e copie localmente para `secrets.h` antes da compilação.
- Veja o guia completo de importação via `git subtree` em [../README.md](../README.md).
