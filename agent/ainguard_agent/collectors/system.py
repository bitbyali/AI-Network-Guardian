import time
from dataclasses import dataclass

import psutil


@dataclass(frozen=True)
class SystemSnapshot:
    cpu_pct: float
    load_1m: float
    ram_pct: float
    ram_used_mb: float
    disk_pct: float
    uptime_sec: int


def _clamp_pct(val: float) -> float:
    return max(0.0, min(100.0, float(val)))


def collect_system_metrics(disk_mount_path: str = "/") -> SystemSnapshot:
    """Collect unprivileged CPU, load, RAM, disk, and uptime metrics via psutil."""
    cpu_pct = _clamp_pct(psutil.cpu_percent(interval=None))

    try:
        load_1m = max(0.0, float(psutil.getloadavg()[0]))
    except (AttributeError, OSError):
        load_1m = round(cpu_pct / 100.0, 3)

    vmem = psutil.virtual_memory()
    ram_pct = _clamp_pct(vmem.percent)
    ram_used_mb = max(0.0, round(vmem.used / (1024.0 * 1024.0), 2))

    disk = psutil.disk_usage(disk_mount_path)
    disk_pct = _clamp_pct(disk.percent)

    uptime_sec = max(0, int(time.time() - psutil.boot_time()))

    return SystemSnapshot(
        cpu_pct=round(cpu_pct, 2),
        load_1m=round(load_1m, 3),
        ram_pct=round(ram_pct, 2),
        ram_used_mb=ram_used_mb,
        disk_pct=round(disk_pct, 2),
        uptime_sec=uptime_sec,
    )
