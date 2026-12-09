from pathlib import Path

from fastapi.testclient import TestClient

from c3po_core.modules.devices_control import load_computers_config
from whatsapp_bot.main import app


def test_load_computers_yaml_and_example_configs():
    """Valida perfis windows/cachyos, prioridade de atividade e ausência de senhas hardcoded."""
    for yaml_path in (Path("config/computers.yaml"), Path("config/computers.example.yaml")):
        assert yaml_path.exists(), f"Arquivo ausente: {yaml_path}"
        raw_text = yaml_path.read_text(encoding="utf-8")
        assert "password:" not in raw_text.lower() or "password_env:" in raw_text.lower()

        cfg = load_computers_config(yaml_path)
        assert cfg.activity_rules.priority_order == [
            "GAMING",
            "CODING",
            "MEDIA",
            "IDLE",
            "AWAY",
            "OFFLINE",
        ]
        assert "windows" in cfg.computers
        assert "cachyos" in cfg.computers

        win = cfg.computers["windows"]
        assert win.os == "windows"
        assert win.wol is not None and win.wol.mac_env == "WIN_MNZ_MAC"
        assert win.ssh is not None and win.ssh.password_env == "WIN_MNZ_PASSWORD"

        cachy = cfg.computers["cachyos"]
        assert cachy.os == "linux"
        assert cachy.wol is not None and cachy.wol.mac_env == "CACHYOS_MAC"
        assert cachy.ssh is not None and cachy.ssh.host_env == "CACHYOS_IP"


def test_resolve_activity_priority_order():
    """Valida a precedência GAMING > CODING > MEDIA > IDLE > AWAY > OFFLINE."""
    cfg = load_computers_config("config/computers.yaml")
    assert cfg.resolve_activity_priority(["CODING", "GAMING"]) == "GAMING"
    assert cfg.resolve_activity_priority(["MEDIA", "CODING"]) == "CODING"
    assert cfg.resolve_activity_priority(["IDLE", "MEDIA"]) == "MEDIA"
    assert cfg.resolve_activity_priority(["AWAY", "IDLE"]) == "IDLE"
    assert cfg.resolve_activity_priority(["OFFLINE", "AWAY"]) == "AWAY"
    assert cfg.resolve_activity_priority([]) == "OFFLINE"


def test_core_v1_health_and_ws_events_routes():
    """Valida os endpoints base /v1/health e WebSocket /ws/events na app FastAPI."""
    client = TestClient(app)

    resp = client.get("/v1/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok", "service": "c3po-core"}

    with client.websocket_connect("/ws/events") as ws:
        ws.send_text("ping")
        assert ws.receive_json() == {"type": "pong"}

        ws.send_text("hello")
        assert ws.receive_json() == {"type": "ack", "payload": "hello"}
