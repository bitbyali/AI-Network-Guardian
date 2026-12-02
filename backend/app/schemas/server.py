import ipaddress
import re
import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,62}[a-z0-9]$")
FQDN_RE = re.compile(
    r"^(?=.{1,253}$)([a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,63}$"
)
SYSTEMD_UNIT_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_.@-]{0,62}(\.service)?$")

VpnTypeLiteral = Literal["pasarguard", "xray", "wireguard", "openvpn", "linux"]
ServerStatusLiteral = Literal["provisioning", "online", "degraded", "offline"]


def validate_systemd_unit_name(unit: str) -> str:
    if not SYSTEMD_UNIT_RE.match(unit):
        raise ValueError(
            f"Invalid systemd unit name '{unit}'. Must match strict allowlist pattern."
        )
    return unit


class ServerCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    slug: str = Field(..., min_length=3, max_length=64)
    display_name: str = Field(..., min_length=2, max_length=128)
    endpoint_host: str = Field(..., min_length=2, max_length=255)
    region: str = Field(default="eu", pattern=r"^[a-z0-9-]{2,32}$")
    vpn_type: VpnTypeLiteral = "linux"
    allowed_services: list[str] = Field(default_factory=list, max_length=20)
    collection_interval_sec: int = Field(default=10, ge=5, le=300)

    @field_validator("slug")
    @classmethod
    def check_slug(cls, value: str) -> str:
        normalized = value.strip().lower()
        if not SLUG_RE.match(normalized):
            raise ValueError("slug must contain only lowercase alphanumeric characters and hyphens")
        return normalized

    @field_validator("endpoint_host")
    @classmethod
    def check_endpoint_host(cls, value: str) -> str:
        host = value.strip()
        if host == "localhost":
            return host
        try:
            ipaddress.ip_address(host)
            return host
        except ValueError:
            pass
        if not FQDN_RE.match(host):
            raise ValueError("endpoint_host must be a valid IPv4/IPv6 address or RFC-1123 FQDN")
        return host

    @field_validator("allowed_services")
    @classmethod
    def check_allowed_services(cls, services: list[str]) -> list[str]:
        if len(services) > 20:
            raise ValueError("allowed_services may contain at most 20 entries")
        seen: list[str] = []
        for svc in services:
            validated = validate_systemd_unit_name(svc)
            if validated not in seen:
                seen.append(validated)
        return seen


class ServerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    slug: str
    opaque_alias: str
    display_name: str
    endpoint_host: str
    region: str
    vpn_type: VpnTypeLiteral
    allowed_services: list[str]
    collection_interval_sec: int
    status: ServerStatusLiteral
    last_seen_at: datetime | None
    created_at: datetime


class ServerProvisionedResponse(BaseModel):
    """Returned ONCE on registration or secret rotation; plaintext agent_token is never stored."""

    server: ServerResponse
    agent_token: str
