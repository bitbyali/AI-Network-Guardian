import asyncio
import os
from collections.abc import Sequence

from ainguard_agent.config import MAX_ALLOWLIST_ITEMS, validate_systemd_unit
from ainguard_agent.models import ServiceStateLiteral

TRUSTED_SYSTEMCTL_PATHS: tuple[str, ...] = ("/usr/bin/systemctl", "/bin/systemctl")
_VALID_STATES: set[str] = {
    "active",
    "inactive",
    "failed",
    "activating",
    "deactivating",
    "unknown",
}


def find_trusted_systemctl() -> str | None:
    for candidate in TRUSTED_SYSTEMCTL_PATHS:
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate
    return None


async def _query_single_unit(
    systemctl_bin: str,
    unit: str,
    timeout_sec: float = 2.0,
) -> ServiceStateLiteral:
    """
    Non-blocking read-only check of a pre-validated systemd unit via create_subprocess_exec.
    Never uses a shell (`shell=False` semantics enforced by execve argument vector).
    """
    safe_unit = validate_systemd_unit(unit)
    proc = await asyncio.create_subprocess_exec(
        systemctl_bin,
        "is-active",
        safe_unit,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
    )
    try:
        stdout_bytes, _ = await asyncio.wait_for(proc.communicate(), timeout=timeout_sec)
        raw_state = stdout_bytes.decode("utf-8", errors="ignore").strip().lower()
        if raw_state in _VALID_STATES:
            return raw_state  # type: ignore[return-value]
        return "unknown"
    except (asyncio.TimeoutError, TimeoutError):
        proc.kill()
        await proc.wait()
        return "unknown"


async def collect_service_states(
    allowed_services: Sequence[str],
    *,
    timeout_sec: float = 2.0,
    systemctl_path: str | None = None,
) -> dict[str, ServiceStateLiteral]:
    if not allowed_services:
        return {}

    validated_units = [validate_systemd_unit(u) for u in list(allowed_services)[:MAX_ALLOWLIST_ITEMS]]
    binary = systemctl_path or find_trusted_systemctl()
    if binary is None:
        # Non-systemd host (e.g., Windows local development) — gracefully omit or report unknown
        return {}

    results = await asyncio.gather(
        *(_query_single_unit(binary, unit, timeout_sec=timeout_sec) for unit in validated_units)
    )
    return dict(zip(validated_units, results, strict=True))
