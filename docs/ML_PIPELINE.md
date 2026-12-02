# Machine Learning, Explainability & Forecasting Pipeline

## 1. 13-Feature Zero-Log Vector (`ml/pipelines/features.py`)

Each telemetry sample is projected onto 13 operational features:
`cpu_pct`, `load_1m`, `ram_pct`, `disk_pct`, `net_rx_bps`, `net_tx_bps`, `net_drop_rate`, `sock_established`, `sock_syn_recv`, `tcp_latency_ms`, `tcp_jitter_ms`, `packet_loss_pct`, and `dns_resolve_ms`. Nullable probe columns are imputed via rolling column medians.

---

## 2. Two-Stage Anomaly Detection

### Stage A — Deterministic Cold-Start (`ml/pipelines/cold_start.py`)
- Active automatically from `15` baseline samples until a verified per-server Isolation Forest model is trained (`>= 60` samples).
- Computes per-feature baseline `median` and `MAD`, bounding scale via domain-calibrated noise floors:
  $$\text{scale}_i = \max(1.4826 \cdot \text{MAD}_i,\; \text{FEATURE\_MIN\_SCALE}_i)$$
- Prevents division-by-zero and micro-jitter false alarms on flat `0.0` baselines (such as `packet_loss_pct` or `net_drop_rate`) while preserving sharp sensitivity to sudden bursts.
- Applies directional upper-tail guards so benign resource cooldowns never trigger false-positive incidents.

### Stage B — Per-Server Isolation Forest (`ml/pipelines/isolation_forest.py`)
- Fits `Pipeline([RobustScaler(), IsolationForest(n_estimators=150, contamination=0.05)])` per server so heterogeneous VPS capacities maintain independent normal envelopes.
- Bundled with baseline statistics and persisted via `skops.io` (`ml/pipelines/registry.py`) alongside SHA-256 checksums verified in memory on every access.

---

## 3. Per-Feature Attribution & Reason Codes (`ml/explainability/attribution.py`)

Every detected anomaly stores normalized attribution weights ($\sum w_i = 1$) alongside `observed`, `baseline_median`, and `z_score`, mapping top contributors to language-neutral `reason_codes` (`CPU_SPIKE`, `SYN_RECV_SURGE`, `PACKET_LOSS_SPIKE`, `MEMORY_PRESSURE`, `LATENCY_DEGRADATION`, `DNS_SLOW_RESOLUTION`, `INTERFACE_DROP_SPIKE`, etc.) localized in English and Persian.

---

## 4. EWMA + Linear Trend Capacity Forecasting (`prediction_service.py`)

- Aggregates 1-minute `time_bucket()` series, smooths short-term variance with EWMA ($\alpha = 0.35$), and computes ordinary least squares hourly slopes (`rising | stable | falling`).
- Projects `hours_to_threshold` (90% saturation ceiling) strictly when slopes are positive and finite, returning `insufficient_data` cleanly when fewer than 6 buckets exist.
