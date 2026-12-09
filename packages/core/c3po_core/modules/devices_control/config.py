from dataclasses import dataclass, field
import os
from pathlib import Path
import re

from dotenv import load_dotenv
from pydantic import BaseModel, Field
import yaml

load_dotenv()

DEFAULT_ACTIVITY_PRIORITY: list[str] = [
    "GAMING",
    "CODING",
    "MEDIA",
    "IDLE",
    "AWAY",
    "OFFLINE",
]


@dataclass(frozen=True)
class WindowsSSHConfig:
    ip: str
    user: str
    password: str = field(repr=False)
    port: int = 22
    timeout: float = 5.0

    def __repr__(self) -> str:
        return (
            f"WindowsSSHConfig(ip={self.ip!r}, user={self.user!r}, "
            f"password='***REDACTED***', port={self.port}, timeout={self.timeout})"
        )

    def __str__(self) -> str:
        return self.__repr__()


@dataclass(frozen=True)
class WindowsWOLConfig:
    mac: str
    mac_bytes: bytes = field(repr=False)
    broadcast: str = "255.255.255.255"
    port: int = 9


class ActivityRulesConfig(BaseModel):
    """Regras centralizadas de prioridade de atividade entre múltiplos PCs."""

    priority_order: list[str] = Field(default_factory=lambda: list(DEFAULT_ACTIVITY_PRIORITY))
    absent_states: list[str] = Field(default_factory=lambda: ["AWAY", "OFFLINE"])
    idle_timeout_seconds: int = 300
    heartbeat_interval_seconds: int = 10

    def resolve_activity_priority(self, states: list[str]) -> str:
        """Retorna o estado mais prioritário conforme `priority_order`."""
        normalized = {str(s).strip().upper() for s in states if s and str(s).strip()}
        for candidate in self.priority_order:
            upper_candidate = candidate.strip().upper()
            if upper_candidate in normalized:
                return upper_candidate
        return self.priority_order[-1].strip().upper() if self.priority_order else "OFFLINE"


class MQTTBrokerConfig(BaseModel):
    """Referência de configuração do broker MQTT sem credenciais hardcoded."""

    broker_host_env: str = "DESKBOT_BROKER"
    default_broker_host: str = "127.0.0.1"
    broker_port: int = 1883
    topic_template: str = "desk/pc/{computer_id}/activity"


class ComputerWOLConfig(BaseModel):
    """Mapeamento de variáveis de ambiente para Wake-on-LAN."""

    mac_env: str
    broadcast_env: str = ""
    port_env: str = ""
    default_broadcast: str = "255.255.255.255"
    default_port: int = 9


class ComputerSSHConfig(BaseModel):
    """Mapeamento de variáveis de ambiente e comandos SSH por perfil de computador."""

    host_env: str
    user_env: str
    password_env: str = ""
    ssh_key_path_env: str = ""
    port_env: str = ""
    timeout_env: str = ""
    default_port: int = 22
    default_timeout: float = 5.0
    commands: dict[str, str] = Field(default_factory=dict)


class ProcessCatalogConfig(BaseModel):
    """Catálogo de processos para classificação de atividade do computador."""

    fullscreen_gaming_detection: bool = False
    gaming: list[str] = Field(default_factory=list)
    coding: list[str] = Field(default_factory=list)
    media: list[str] = Field(default_factory=list)


class ComputerProfileConfig(BaseModel):
    """Perfil declarativo de um computador gerenciado (ex: windows, cachyos)."""

    display_name: str
    os: str
    enabled: bool = True
    mqtt_client_id: str
    activity_topic: str
    capabilities: list[str] = Field(default_factory=list)
    wol: ComputerWOLConfig | None = None
    ssh: ComputerSSHConfig | None = None
    process_catalogs: ProcessCatalogConfig = Field(default_factory=ProcessCatalogConfig)


class ComputersRegistryConfig(BaseModel):
    """Configuração raiz carregada de `config/computers.yaml`."""

    activity_rules: ActivityRulesConfig = Field(default_factory=ActivityRulesConfig)
    mqtt: MQTTBrokerConfig = Field(default_factory=MQTTBrokerConfig)
    computers: dict[str, ComputerProfileConfig] = Field(default_factory=dict)

    def resolve_activity_priority(self, states: list[str]) -> str:
        """Delega a resolução de prioridade de estados para `activity_rules`."""
        return self.activity_rules.resolve_activity_priority(states)


def load_computers_config(filepath: str | Path = "config/computers.yaml") -> ComputersRegistryConfig:
    """Carrega e valida a configuração centralizada de computadores a partir de YAML."""
    path = Path(filepath)
    if not path.exists():
        return ComputersRegistryConfig()

    raw_text = path.read_text(encoding="utf-8")
    data = yaml.safe_load(raw_text) or {}
    return ComputersRegistryConfig.model_validate(data)


def parse_mac_address(raw_mac: str) -> tuple[str, bytes]:
    """Valida e normaliza um endereço MAC nos formatos AA:BB:CC:DD:EE:FF, AA-BB-CC-DD-EE-FF ou AABBCCDDEEFF.

    Retorna:
        tuple[str, bytes]: (canonical_mac ex: 'AA-BB-CC-DD-EE-FF', bytes de 6 octetos)
    """
    if not raw_mac or not raw_mac.strip():
        raise ValueError("Endereço MAC (WIN_MNZ_MAC) não configurado ou vazio.")

    cleaned = re.sub(r"[:\-\.\s]", "", raw_mac.strip())
    if not re.fullmatch(r"[0-9a-fA-F]{12}", cleaned):
        raise ValueError(
            f"Endereço MAC inválido ({raw_mac!r}): deve conter exatamente 12 caracteres hexadecimais."
        )

    upper_hex = cleaned.upper()
    canonical_mac = "-".join(upper_hex[i : i + 2] for i in range(0, 12, 2))
    mac_bytes = bytes.fromhex(upper_hex)
    return canonical_mac, mac_bytes


def get_windows_wol_config() -> WindowsWOLConfig:
    """Lê e valida as variáveis de ambiente para Wake-on-LAN (WOL) do PC Windows."""
    raw_mac = (
        os.getenv("WIN_MNZ_MAC")
        or os.getenv("WIN_MNZ_MAC_ADDRESS")
        or os.getenv("WIN_MAC")
        or ""
    ).strip()

    canonical_mac, mac_bytes = parse_mac_address(raw_mac)

    broadcast = os.getenv("WIN_MNZ_BROADCAST", "255.255.255.255").strip() or "255.255.255.255"

    raw_port = os.getenv("WIN_MNZ_WOL_PORT", "9").strip()
    try:
        port = int(raw_port)
        if not (1 <= port <= 65535):
            raise ValueError("Porta fora do intervalo permitido (1-65535).")
    except ValueError as exc:
        raise ValueError(f"WIN_MNZ_WOL_PORT inválido ({raw_port!r}): deve ser um inteiro entre 1 e 65535.") from exc

    return WindowsWOLConfig(
        mac=canonical_mac,
        mac_bytes=mac_bytes,
        broadcast=broadcast,
        port=port,
    )


def get_windows_ssh_config() -> WindowsSSHConfig:
    """Lê e valida as variáveis de ambiente para conexão SSH com o PC Windows.

    Nunca inclui o valor de `WIN_MNZ_PASSWORD` em logs ou mensagens de erro.
    """
    ip = os.getenv("WIN_MNZ_IP", "").strip()
    user = os.getenv("WIN_MNZ_USER", "").strip()
    password = os.getenv("WIN_MNZ_PASSWORD", "")

    missing = []
    if not ip:
        missing.append("WIN_MNZ_IP")
    if not user:
        missing.append("WIN_MNZ_USER")
    if not password:
        missing.append("WIN_MNZ_PASSWORD")

    if missing:
        raise ValueError(
            f"Variáveis de ambiente obrigatórias ausentes para SSH do Windows: {', '.join(missing)}"
        )

    raw_port = os.getenv("WIN_MNZ_PORT", "22").strip()
    try:
        port = int(raw_port)
        if not (1 <= port <= 65535):
            raise ValueError("Porta fora do intervalo permitido (1-65535).")
    except ValueError as exc:
        raise ValueError(f"WIN_MNZ_PORT inválido ({raw_port!r}): deve ser um inteiro entre 1 e 65535.") from exc

    raw_timeout = os.getenv("WIN_MNZ_TIMEOUT", "5").strip()
    try:
        timeout = float(raw_timeout)
        if timeout <= 0:
            raise ValueError("Timeout deve ser maior que zero.")
    except ValueError as exc:
        raise ValueError(f"WIN_MNZ_TIMEOUT inválido ({raw_timeout!r}): deve ser um número positivo.") from exc

    return WindowsSSHConfig(
        ip=ip,
        user=user,
        password=password,
        port=port,
        timeout=timeout,
    )
