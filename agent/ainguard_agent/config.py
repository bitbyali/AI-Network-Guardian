import hashlib
import ipaddress
import logging
import os
import re
import stat
import uuid
from dataclasses import dataclass, field
from pathlib import Path

logger = logging.getLogger("ainguard_agent.config")

FQDN_RE = re.compile(
    r"^(?=.{1,253}$)([a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,63}$"
)
SYSTEMD_UNIT_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_.@-]{0,62}(\.service)?$")
MAX_ALLOWLIST_ITEMS = 20


def validate_host_allowlist(host: str, field_name: str = "host") -> str:
    cleaned = host.strip()
    if cleaned == "localhost":
        return cleaned
    try:
        ipaddress.ip_address(cleaned)
        return cleaned
    except ValueError:
        pass
    if not FQDN_RE.match(cleaned):
        raise ValueError(f"{field_name} '{cleaned}' is not a valid IPv4/IPv6 address or FQDN")
    return cleaned


def validate_systemd_unit(unit: str) -> str:
    cleaned = unit.strip()
    if not SYSTEMD_UNIT_RE.match(cleaned):
        raise ValueError(f"Invalid systemd unit '{cleaned}': fails strict allowlist regex")
    return cleaned


def _parse_dotenv_file(env_path: Path, *, strict_permissions: bool = True) -> dict[str, str]:
    if not env_path.is_file():
        raise FileNotFoundError(f"Environment file not found: {env_path}")

    # On POSIX systems, enforce chmod 0600 (reject group/world-readable secret files)
    if os.name == "posix":
        mode = stat.S_IMODE(env_path.stat().st_mode)
        if mode & 0o077:
            msg = (
                f"Insecure permissions {oct(mode)} on {env_path}; "
                "must be 0600 (owner read/write only)"
            )
            if strict_permissions:
                raise PermissionError(msg)
            logger.warning(msg)

    parsed: dict[str, str] = {}
    for raw_line in env_path.read_text(encoding="utf-8-sig").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if len(val) >= 2 and val[0] == "'" and val[-1] == "'":
            val = val[1:-1].replace("\\'", "'")
        elif len(val) >= 2 and val[0] == '"' and val[-1] == '"':
            val = val[1:-1]
        parsed[key] = val
    return parsed


@dataclass(frozen=True)
class AgentConfig:
    """
    Immutable runtime configuration for ainguard-agent.
    Raw AGENT_TOKEN is immediately hashed into a 32-byte signing_key and never retained in repr.
    """

    backend_url: str
    server_id: uuid.UUID
    signing_key: bytes = field(repr=False)
    collection_interval_sec: float = 10.0
    allowed_ports: tuple[int, ...] = (443,)
    allowed_services: tuple[str, ...] = ()
    disk_mount_path: str = "/"
    probe_tcp_host: str | None = "1.1.1.1"
    probe_tcp_port: int = 443
    probe_tcp_count: int = 3
    probe_timeout_sec: float = 2.0
    probe_dns_qname: str | None = "cloudflare.com"
    ca_bundle_path: str | None = None
    buffer_max_samples: int = 500
    max_drain_per_cycle: int = 25

    def __repr__(self) -> str:
        return (
            f"AgentConfig(backend_url={self.backend_url!r}, server_id={str(self.server_id)!r}, "
            f"signing_key='<REDACTED>', interval={self.collection_interval_sec}s, "
            f"allowed_ports={self.allowed_ports}, allowed_services={self.allowed_services})"
        )

    @classmethod
    def from_env(
        cls,
        env_file: str | Path | None = None,
        *,
        strict_permissions: bool = True,
    ) -> "AgentConfig":
        merged: dict[str, str] = {}

        candidate_file = env_file or os.environ.get("AINGUARD_ENV_FILE")
        if candidate_file:
            merged.update(
                _parse_dotenv_file(Path(candidate_file), strict_permissions=strict_permissions)
            )
        elif os.name == "posix" and Path("/etc/ainguard/agent.env").is_file():
            merged.update(
                _parse_dotenv_file(
                    Path("/etc/ainguard/agent.env"),
                    strict_permissions=strict_permissions,
                )
            )

        # Process environment variables override file values
        for key, val in os.environ.items():
            if key.startswith("AINGUARD_"):
                merged[key] = val

        backend_url = merged.get("AINGUARD_BACKEND_URL", "").strip().rstrip("/")
        if not backend_url.startswith(("https://", "http://")):
            raise ValueError(
                "AINGUARD_BACKEND_URL is required and must start with https:// (or http:// in local dev)"
            )

        raw_server_id = merged.get("AINGUARD_SERVER_ID", "").strip()
        if not raw_server_id:
            raise ValueError("AINGUARD_SERVER_ID is required")
        server_id = uuid.UUID(raw_server_id)

        raw_token = merged.get("AINGUARD_AGENT_TOKEN", "").strip()
        if len(raw_token) < 16:
            raise ValueError("AINGUARD_AGENT_TOKEN is missing or invalid")
        signing_key = hashlib.sha256(raw_token.encode("utf-8")).digest()
        del raw_token

        interval = float(merged.get("AINGUARD_INTERVAL_SEC", "10"))
        if not (1.0 <= interval <= 300.0):
            raise ValueError("AINGUARD_INTERVAL_SEC must be between 1 and 300 seconds")

        raw_ports = merged.get("AINGUARD_ALLOWED_PORTS", "443").strip()
        ports: list[int] = []
        if raw_ports:
            for item in raw_ports.split(","):
                tok = item.strip()
                if not tok:
                    continue
                port_int = int(tok)
                if not (1 <= port_int <= 65535):
                    raise ValueError(f"Port {port_int} outside valid range 1..65535")
                if port_int not in ports:
                    ports.append(port_int)
        if len(ports) > MAX_ALLOWLIST_ITEMS:
            raise ValueError(f"AINGUARD_ALLOWED_PORTS cannot exceed {MAX_ALLOWLIST_ITEMS} ports")

        raw_services = merged.get("AINGUARD_ALLOWED_SERVICES", "").strip()
        services: list[str] = []
        if raw_services:
            for item in raw_services.split(","):
                tok = item.strip()
                if not tok:
                    continue
                unit = validate_systemd_unit(tok)
                if unit not in services:
                    services.append(unit)
        if len(services) > MAX_ALLOWLIST_ITEMS:
            raise ValueError(
                f"AINGUARD_ALLOWED_SERVICES cannot exceed {MAX_ALLOWLIST_ITEMS} units"
            )

        probe_host_raw = merged.get("AINGUARD_PROBE_TCP_HOST", "1.1.1.1").strip()
        probe_host = (
            validate_host_allowlist(probe_host_raw, "AINGUARD_PROBE_TCP_HOST")
            if probe_host_raw
            else None
        )
        probe_port = int(merged.get("AINGUARD_PROBE_TCP_PORT", "443"))
        if not (1 <= probe_port <= 65535):
            raise ValueError("AINGUARD_PROBE_TCP_PORT must be in 1..65535")

        probe_dns_raw = merged.get("AINGUARD_PROBE_DNS_QNAME", "cloudflare.com").strip()
        probe_dns = (
            validate_host_allowlist(probe_dns_raw, "AINGUARD_PROBE_DNS_QNAME")
            if probe_dns_raw
            else None
        )

        ca_bundle = merged.get("AINGUARD_CA_BUNDLE", "").strip() or None
        if ca_bundle and not Path(ca_bundle).is_file():
            raise FileNotFoundError(f"Configured AINGUARD_CA_BUNDLE does not exist: {ca_bundle}")

        buffer_max = int(merged.get("AINGUARD_BUFFER_MAX_SAMPLES", "500"))
        if not (10 <= buffer_max <= 5000):
            raise ValueError("AINGUARD_BUFFER_MAX_SAMPLES must be between 10 and 5000")

        max_drain = int(merged.get("AINGUARD_MAX_DRAIN_PER_CYCLE", "25"))
        if not (1 <= max_drain <= 200):
            raise ValueError("AINGUARD_MAX_DRAIN_PER_CYCLE must be between 1 and 200")

        default_mount = "C:\\" if os.name == "nt" else "/"
        disk_mount = merged.get("AINGUARD_DISK_MOUNT", default_mount).strip() or default_mount

        return cls(
            backend_url=backend_url,
            server_id=server_id,
            signing_key=signing_key,
            collection_interval_sec=interval,
            allowed_ports=tuple(ports),
            allowed_services=tuple(services),
            disk_mount_path=disk_mount,
            probe_tcp_host=probe_host,
            probe_tcp_port=probe_port,
            probe_dns_qname=probe_dns,
            ca_bundle_path=ca_bundle,
            buffer_max_samples=buffer_max,
            max_drain_per_cycle=max_drain,
        )
