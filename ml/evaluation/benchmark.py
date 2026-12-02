import math
import random
from typing import Any

from ml.pipelines.cold_start import score_cold_start
from ml.pipelines.isolation_forest import (
    score_with_isolation_forest,
    train_isolation_forest_bundle,
)


def _generate_baseline_row(rng: random.Random, step: int) -> dict[str, float]:
    wave = math.sin(step / 8.0)
    cpu = max(3.0, 24.0 + 5.0 * wave + rng.gauss(0.0, 2.0))
    rx = max(1e6, 20_000_000.0 + 3_000_000.0 * wave + rng.gauss(0.0, 500_000.0))
    tx = max(1e6, 19_000_000.0 + 2_800_000.0 * wave + rng.gauss(0.0, 500_000.0))
    return {
        "cpu_pct": round(cpu, 2),
        "load_1m": round((cpu / 100.0) * 2.0 + rng.uniform(-0.05, 0.05), 3),
        "ram_pct": round(46.0 + 1.5 * wave + rng.gauss(0.0, 0.9), 2),
        "disk_pct": 33.0,
        "net_rx_bps": round(rx, 2),
        "net_tx_bps": round(tx, 2),
        "net_drop_rate": 0.0,  # Flat zero baseline to test Zero-MAD safety
        "sock_established": int(210 + 20 * wave + rng.randint(-8, 8)),
        "sock_syn_recv": rng.randint(1, 4),
        "tcp_latency_ms": round(18.0 + rng.gauss(0.0, 1.5), 2),
        "tcp_jitter_ms": round(2.0 + abs(rng.gauss(0.0, 0.5)), 2),
        "packet_loss_pct": 0.0,  # Flat zero baseline
        "dns_resolve_ms": round(9.0 + rng.gauss(0.0, 1.0), 2),
    }


def _generate_fault_row(rng: random.Random, step: int, kind: str) -> dict[str, float]:
    row = _generate_baseline_row(rng, step)
    if kind == "cpu_spike":
        row["cpu_pct"] = round(rng.uniform(91.0, 99.2), 2)
        row["load_1m"] = round(rng.uniform(6.0, 10.5), 3)
    elif kind == "syn_flood":
        row["sock_syn_recv"] = rng.randint(450, 1100)
        row["net_drop_rate"] = round(rng.uniform(18.0, 55.0), 2)
    elif kind == "packet_loss_burst":
        row["packet_loss_pct"] = round(rng.uniform(12.0, 30.0), 2)
        row["tcp_latency_ms"] = round(rng.uniform(195.0, 320.0), 2)
        row["tcp_jitter_ms"] = round(rng.uniform(42.0, 88.0), 2)
    elif kind == "memory_pressure":
        row["ram_pct"] = round(rng.uniform(90.0, 98.5), 2)
    return row


def _compute_metrics(y_true: list[bool], y_pred: list[bool]) -> dict[str, float]:
    tp = sum(1 for t, p in zip(y_true, y_pred, strict=True) if t and p)
    fp = sum(1 for t, p in zip(y_true, y_pred, strict=True) if (not t) and p)
    fn = sum(1 for t, p in zip(y_true, y_pred, strict=True) if t and (not p))
    tn = sum(1 for t, p in zip(y_true, y_pred, strict=True) if (not t) and (not p))

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (
        (2 * precision * recall / (precision + recall))
        if (precision + recall) > 0
        else 0.0
    )
    fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0
    return {
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "false_positive_rate": round(fpr, 4),
    }


def run_synthetic_benchmark(seed: int = 2026) -> dict[str, dict[str, Any]]:
    rng = random.Random(seed)
    train_rows = [_generate_baseline_row(rng, i) for i in range(180)]

    eval_rows: list[dict[str, float]] = []
    eval_labels: list[bool] = []

    # 60 normal test samples (including micro-jitter on flat-zero packet_loss_pct = 0.2%)
    for i in range(60):
        normal_row = _generate_baseline_row(rng, 200 + i)
        if i % 5 == 0:
            normal_row["packet_loss_pct"] = 0.2
            normal_row["net_drop_rate"] = 0.1
        eval_rows.append(normal_row)
        eval_labels.append(False)

    # 40 labeled synthetic fault samples across 4 fault classes
    fault_kinds = ("cpu_spike", "syn_flood", "packet_loss_burst", "memory_pressure")
    for i in range(40):
        fault_row = _generate_fault_row(rng, 300 + i, fault_kinds[i % len(fault_kinds)])
        eval_rows.append(fault_row)
        eval_labels.append(True)

    # Stage 1: Cold-Start Detector evaluation
    cs_preds: list[bool] = []
    for row in eval_rows:
        dec = score_cold_start(train_rows[-60:], row, min_samples=15)
        cs_preds.append(bool(dec and dec.is_anomaly))

    # Stage 2: Per-Server Isolation Forest evaluation
    bundle, train_meta = train_isolation_forest_bundle(
        train_rows, version="bench-v1", contamination=0.03, random_state=seed
    )
    if_preds: list[bool] = []
    for row in eval_rows:
        dec = score_with_isolation_forest(bundle, row)
        if_preds.append(dec.is_anomaly)

    return {
        "cold_start_mad": _compute_metrics(eval_labels, cs_preds),
        "isolation_forest": {
            **_compute_metrics(eval_labels, if_preds),
            "train_samples": train_meta["sample_count"],
        },
    }


def main() -> int:
    results = run_synthetic_benchmark()
    print("=== AI Network Guardian — Synthetic Fault Detection Benchmark ===")
    for detector, stats in results.items():
        print(
            f"[{detector}] Precision={stats['precision']:.4f} | "
            f"Recall={stats['recall']:.4f} | F1={stats['f1']:.4f} | "
            f"FPR={stats['false_positive_rate']:.4f}"
        )
        if stats["f1"] < 0.90:
            raise SystemExit(f"Benchmark F1 below 0.90 threshold for {detector}: {stats}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
