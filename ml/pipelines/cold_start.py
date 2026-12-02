from collections.abc import Mapping, Sequence
from typing import Any

from ml.explainability.attribution import compute_feature_attributions
from ml.pipelines.features import (
    ScoringDecision,
    compute_baseline_stats,
    extract_feature_matrix,
    impute_single_vector,
    row_to_raw_vector,
    vector_to_snapshot,
)


def score_cold_start(
    baseline_rows: Sequence[Mapping[str, Any]],
    candidate_row: Mapping[str, Any],
    *,
    min_samples: int = 15,
    warning_z: float = 4.0,
    critical_z: float = 7.0,
) -> ScoringDecision | None:
    """
    Deterministic Cold-Start anomaly detector using rolling Median + MAD with Zero-MAD scale floors.
    Returns `None` while baseline history is still warming up (`len(baseline_rows) < min_samples`).
    """
    if len(baseline_rows) < min_samples:
        return None

    matrix, medians = extract_feature_matrix(baseline_rows)
    baseline_stats = compute_baseline_stats(matrix)
    candidate_vec = impute_single_vector(row_to_raw_vector(candidate_row), medians)

    attributions, reason_codes, max_eff_z = compute_feature_attributions(
        candidate_vec,
        baseline_stats,
        reason_z_threshold=warning_z,
        is_multivariate_outlier=False,
    )

    is_anomaly = max_eff_z >= warning_z and len(reason_codes) > 0
    if max_eff_z >= critical_z:
        severity = "critical"
    elif max_eff_z >= warning_z:
        severity = "warning"
    else:
        severity = "info"

    return ScoringDecision(
        is_anomaly=is_anomaly,
        anomaly_score=max_eff_z,
        severity=severity,
        detector_type="zscore_coldstart",
        model_version=None,
        reason_codes=reason_codes,
        feature_attributions=attributions,
        metric_snapshot=vector_to_snapshot(candidate_vec),
    )
