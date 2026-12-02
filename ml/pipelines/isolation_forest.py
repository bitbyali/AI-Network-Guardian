from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import RobustScaler

from ml.explainability.attribution import compute_feature_attributions
from ml.pipelines.features import (
    FEATURE_NAMES,
    ScoringDecision,
    compute_baseline_stats,
    extract_feature_matrix,
    impute_single_vector,
    row_to_raw_vector,
    vector_to_snapshot,
)


def train_isolation_forest_bundle(
    training_rows: Sequence[Mapping[str, Any]],
    *,
    version: str,
    contamination: float = 0.05,
    n_estimators: int = 150,
    random_state: int = 42,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """
    Train a per-server RobustScaler + IsolationForest pipeline and package it using strictly
    built-in, numpy, and scikit-learn types for safe `skops.io` serialization.
    """
    matrix, medians = extract_feature_matrix(training_rows)
    if matrix.shape[0] < 10:
        raise ValueError(f"Insufficient training rows ({matrix.shape[0]}); need at least 10")

    baseline_stats = compute_baseline_stats(matrix)

    pipeline = Pipeline(
        steps=[
            ("scaler", RobustScaler()),
            (
                "iforest",
                IsolationForest(
                    n_estimators=n_estimators,
                    contamination=contamination,
                    random_state=random_state,
                ),
            ),
        ]
    )
    pipeline.fit(matrix)

    decision_scores = pipeline.decision_function(matrix)
    outlier_ratio = float(np.mean(decision_scores < 0.0))

    bundle: dict[str, Any] = {
        "version": version,
        "feature_names": list(FEATURE_NAMES),
        "medians": medians,
        "baseline_stats": baseline_stats,
        "pipeline": pipeline,
    }
    training_metrics: dict[str, Any] = {
        "sample_count": int(matrix.shape[0]),
        "feature_count": int(matrix.shape[1]),
        "contamination": contamination,
        "n_estimators": n_estimators,
        "train_outlier_ratio": round(outlier_ratio, 4),
        "decision_score_p05": round(float(np.percentile(decision_scores, 5)), 4),
        "decision_score_median": round(float(np.median(decision_scores)), 4),
    }
    return bundle, training_metrics


def score_with_isolation_forest(
    bundle: dict[str, Any],
    candidate_row: Mapping[str, Any],
    *,
    min_directional_z: float = 3.2,
    critical_z: float = 7.0,
) -> ScoringDecision:
    """
    Score a single telemetry sample with a checksum-verified Isolation Forest bundle.
    Combines multivariate Isolation Forest decision boundary with directional Z-score attribution
    so benign downward cooldowns never trigger false-positive incidents.
    """
    pipeline: Pipeline = bundle["pipeline"]
    medians: np.ndarray = np.asarray(bundle["medians"], dtype=np.float64)
    baseline_stats: dict[str, dict[str, float]] = bundle["baseline_stats"]
    version: str = str(bundle["version"])

    candidate_vec = impute_single_vector(row_to_raw_vector(candidate_row), medians)
    x_2d = candidate_vec.reshape(1, -1)

    decision_val = float(pipeline.decision_function(x_2d)[0])
    raw_if_anomaly_score = round(float(-pipeline.score_samples(x_2d)[0]), 4)
    if_flagged = decision_val < 0.0

    attributions, reason_codes, max_eff_z = compute_feature_attributions(
        candidate_vec,
        baseline_stats,
        reason_z_threshold=min_directional_z,
        is_multivariate_outlier=if_flagged,
    )

    # Trigger when IF flags an outlier with meaningful upward/operational deviation,
    # OR when an extreme operational spike (max_eff_z >= critical_z) occurs.
    is_anomaly = (if_flagged and max_eff_z >= 2.5 and len(reason_codes) > 0) or (
        max_eff_z >= critical_z and len(reason_codes) > 0
    )

    if max_eff_z >= critical_z or (is_anomaly and decision_val < -0.12):
        severity = "critical"
    elif is_anomaly:
        severity = "warning"
    else:
        severity = "info"

    return ScoringDecision(
        is_anomaly=is_anomaly,
        anomaly_score=raw_if_anomaly_score,
        severity=severity,
        detector_type="isolation_forest",
        model_version=version,
        reason_codes=reason_codes if is_anomaly else [],
        feature_attributions=attributions,
        metric_snapshot=vector_to_snapshot(candidate_vec),
    )
