from typing import Any

import numpy as np

from ml.pipelines.features import FEATURE_NAMES, UPPER_TAIL_ONLY_FEATURES

# Language-neutral machine-readable reason codes (localized in EN/FA presentation & AI synthesis)
FEATURE_REASON_CODE_MAP: dict[str, str] = {
    "cpu_pct": "CPU_SPIKE",
    "load_1m": "LOAD_SURGE",
    "ram_pct": "MEMORY_PRESSURE",
    "disk_pct": "DISK_NEAR_CAPACITY",
    "net_rx_bps": "TRAFFIC_VOLUME_ANOMALY",
    "net_tx_bps": "TRAFFIC_VOLUME_ANOMALY",
    "net_drop_rate": "INTERFACE_DROP_SPIKE",
    "sock_established": "SESSION_COUNT_ANOMALY",
    "sock_syn_recv": "SYN_RECV_SURGE",
    "tcp_latency_ms": "LATENCY_DEGRADATION",
    "tcp_jitter_ms": "JITTER_INSTABILITY",
    "packet_loss_pct": "PACKET_LOSS_SPIKE",
    "dns_resolve_ms": "DNS_SLOW_RESOLUTION",
}


def compute_feature_attributions(
    observed_vec: np.ndarray,
    baseline_stats: dict[str, dict[str, float]],
    *,
    reason_z_threshold: float = 3.2,
    is_multivariate_outlier: bool = False,
) -> tuple[dict[str, dict[str, float]], list[str], float]:
    """
    Compute normalized per-feature attribution weights (`sum == 1.0`), signed Z-scores,
    max directional Z-score, and deduplicated language-neutral `reason_codes`.
    """
    directional_z: list[float] = []
    signed_z_map: dict[str, float] = {}
    medians_map: dict[str, float] = {}

    for idx, feat in enumerate(FEATURE_NAMES):
        obs = float(observed_vec[idx])
        f_stats = baseline_stats[feat]
        med = float(f_stats["median"])
        scale = max(float(f_stats["scale"]), 1e-6)
        delta = obs - med
        signed_z = delta / scale

        if feat in UPPER_TAIL_ONLY_FEATURES and delta <= 0.0:
            eff_z = 0.0
        else:
            eff_z = abs(signed_z)

        directional_z.append(eff_z)
        signed_z_map[feat] = signed_z
        medians_map[feat] = med

    total_eff_z = sum(directional_z)
    max_eff_z = max(directional_z) if directional_z else 0.0

    attributions: dict[str, dict[str, float]] = {}
    ranked_features: list[tuple[str, float]] = []

    for idx, feat in enumerate(FEATURE_NAMES):
        eff_z = directional_z[idx]
        weight = (eff_z / total_eff_z) if total_eff_z > 0.0 else 0.0
        attributions[feat] = {
            "observed": round(float(observed_vec[idx]), 4),
            "baseline_median": round(medians_map[feat], 4),
            "z_score": round(signed_z_map[feat], 3),
            "weight": round(weight, 4),
        }
        ranked_features.append((feat, eff_z))

    ranked_features.sort(key=lambda item: item[1], reverse=True)

    reason_codes: list[str] = []
    for feat, eff_z in ranked_features:
        if eff_z < reason_z_threshold:
            break
        code = FEATURE_REASON_CODE_MAP[feat]
        if code not in reason_codes:
            reason_codes.append(code)
        if len(reason_codes) >= 4:
            break

    if not reason_codes and is_multivariate_outlier:
        reason_codes.append("MULTI_METRIC_OUTLIER")

    return attributions, reason_codes, round(max_eff_z, 4)


def build_language_neutral_incident_payload(
    *,
    detector_type: str,
    model_version: str | None,
    anomaly_score: float,
    reason_codes: list[str],
    feature_attributions: dict[str, dict[str, float]],
) -> dict[str, Any]:
    """
    Build structured, strictly language-neutral telemetry context for EN/FA UI & AI rendering.
    Contains zero hardcoded English prose and zero client PII.
    """
    top_contributors = sorted(
        (
            {
                "feature": feat,
                "observed": vals["observed"],
                "baseline_median": vals["baseline_median"],
                "z_score": vals["z_score"],
                "weight": vals["weight"],
            }
            for feat, vals in feature_attributions.items()
            if vals["weight"] > 0.0
        ),
        key=lambda item: item["weight"],
        reverse=True,
    )[:5]

    return {
        "schema_version": 1,
        "detector_type": detector_type,
        "model_version": model_version,
        "anomaly_score": round(anomaly_score, 4),
        "reason_codes": reason_codes,
        "top_contributors": top_contributors,
    }
