from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np

# 13 strictly Zero-Log operational server features
FEATURE_NAMES: tuple[str, ...] = (
    "cpu_pct",
    "load_1m",
    "ram_pct",
    "disk_pct",
    "net_rx_bps",
    "net_tx_bps",
    "net_drop_rate",
    "sock_established",
    "sock_syn_recv",
    "tcp_latency_ms",
    "tcp_jitter_ms",
    "packet_loss_pct",
    "dns_resolve_ms",
)

# Domain-calibrated minimum scale / noise-floor constants.
# Prevents division-by-zero AND micro-jitter false positives when MAD == 0 (e.g., flat 0.0% packet loss),
# while guaranteeing sudden spikes from zero (e.g., 0% -> 15% packet loss) produce sharp Z-scores.
FEATURE_MIN_SCALE: dict[str, float] = {
    "cpu_pct": 3.5,
    "load_1m": 0.25,
    "ram_pct": 2.5,
    "disk_pct": 1.5,
    "net_rx_bps": 1_000_000.0,
    "net_tx_bps": 1_000_000.0,
    "net_drop_rate": 1.5,
    "sock_established": 15.0,
    "sock_syn_recv": 8.0,
    "tcp_latency_ms": 5.0,
    "tcp_jitter_ms": 2.5,
    "packet_loss_pct": 1.0,
    "dns_resolve_ms": 6.0,
}

# Metrics where ONLY upward excursions above baseline represent operational degradation
UPPER_TAIL_ONLY_FEATURES: frozenset[str] = frozenset(
    {
        "cpu_pct",
        "load_1m",
        "ram_pct",
        "disk_pct",
        "net_drop_rate",
        "sock_syn_recv",
        "tcp_latency_ms",
        "tcp_jitter_ms",
        "packet_loss_pct",
        "dns_resolve_ms",
    }
)


@dataclass(frozen=True)
class ScoringDecision:
    is_anomaly: bool
    anomaly_score: float
    severity: str  # 'info' | 'warning' | 'critical'
    detector_type: str  # 'zscore_coldstart' | 'isolation_forest'
    model_version: str | None
    reason_codes: list[str]
    feature_attributions: dict[str, dict[str, float]]
    metric_snapshot: dict[str, float]


def row_to_raw_vector(row: Mapping[str, Any]) -> np.ndarray:
    vals: list[float] = []
    for name in FEATURE_NAMES:
        raw = row.get(name)
        if raw is None:
            vals.append(np.nan)
        else:
            vals.append(float(raw))
    return np.asarray(vals, dtype=np.float64)


def extract_feature_matrix(
    rows: Sequence[Mapping[str, Any]],
) -> tuple[np.ndarray, np.ndarray]:
    """
    Convert metric rows into an imputed `(N, F)` float64 matrix and `(F,)` column medians.
    Nullable probe columns (`tcp_latency_ms`, `dns_resolve_ms`, etc.) are imputed using the
    rolling column median (falling back to 0.0 if all values are null).
    """
    if not rows:
        empty_medians = np.zeros(len(FEATURE_NAMES), dtype=np.float64)
        return np.empty((0, len(FEATURE_NAMES)), dtype=np.float64), empty_medians

    raw_mat = np.vstack([row_to_raw_vector(r) for r in rows])
    medians = np.zeros(len(FEATURE_NAMES), dtype=np.float64)
    for col_idx in range(raw_mat.shape[1]):
        col = raw_mat[:, col_idx]
        valid = col[~np.isnan(col)]
        med = float(np.median(valid)) if valid.size > 0 else 0.0
        medians[col_idx] = med
        nan_mask = np.isnan(col)
        if np.any(nan_mask):
            raw_mat[nan_mask, col_idx] = med

    return raw_mat, medians


def impute_single_vector(raw_vec: np.ndarray, baseline_medians: np.ndarray) -> np.ndarray:
    out = raw_vec.copy()
    nan_mask = np.isnan(out)
    if np.any(nan_mask):
        out[nan_mask] = baseline_medians[nan_mask]
    return out


def compute_baseline_stats(matrix: np.ndarray) -> dict[str, dict[str, float]]:
    """
    Compute robust per-feature baseline statistics (`median`, `mad`, `std`, `p95`, `scale`).
    Guarantees `scale >= FEATURE_MIN_SCALE[feat]` so flat zero-MAD baselines never divide by zero
    or trigger on negligible background noise.
    """
    stats: dict[str, dict[str, float]] = {}
    for idx, feat in enumerate(FEATURE_NAMES):
        col = matrix[:, idx]
        median = float(np.median(col))
        mad = float(np.median(np.abs(col - median)))
        robust_sigma = 1.4826 * mad
        std = float(np.std(col))
        p95 = float(np.percentile(col, 95))
        min_floor = FEATURE_MIN_SCALE[feat]
        effective_scale = max(robust_sigma, min_floor)

        stats[feat] = {
            "median": round(median, 4),
            "mad": round(mad, 4),
            "std": round(std, 4),
            "p95": round(p95, 4),
            "scale": round(effective_scale, 4),
        }
    return stats


def vector_to_snapshot(vec: np.ndarray) -> dict[str, float]:
    return {
        feat: round(float(vec[idx]), 4) for idx, feat in enumerate(FEATURE_NAMES)
    }
