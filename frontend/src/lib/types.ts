export type UserRole = "admin" | "operator" | "viewer";
export type SupportedLocale = "en" | "fa";
export type VpnType = "pasarguard" | "xray" | "wireguard" | "openvpn" | "linux";
export type ServerStatus = "provisioning" | "online" | "degraded" | "offline";
export type BucketInterval = "10s" | "1m" | "5m" | "1h";
export type SseConnectionState = "connected" | "reconnecting" | "offline";
export type SeverityLevel = "info" | "warning" | "critical";
export type AlertStatus = "open" | "acknowledged" | "resolved";
export type DetectorMode = "zscore_coldstart" | "isolation_forest";
export type TrendDirection = "rising" | "stable" | "falling";
export type FocusTopic = "root_cause" | "mitigation" | "capacity" | "executive_summary";

export interface UserProfile {
  id: string;
  username: string;
  email: string;
  role: UserRole;
  preferred_locale: SupportedLocale;
  is_active: boolean;
  last_login_at: string | null;
  created_at: string;
}

export interface AuthSessionResponse {
  user: UserProfile;
  csrf_token: string;
}

export interface ServerRecord {
  id: string;
  slug: string;
  opaque_alias: string;
  display_name: string;
  endpoint_host: string;
  region: string;
  vpn_type: VpnType;
  allowed_services: string[];
  collection_interval_sec: number;
  status: ServerStatus;
  last_seen_at: string | null;
  created_at: string;
}

export interface ServerCreatePayload {
  slug: string;
  display_name: string;
  endpoint_host: string;
  region: string;
  vpn_type: VpnType;
  allowed_services: string[];
  collection_interval_sec: number;
}

export interface ServerProvisionedResponse {
  server: ServerRecord;
  agent_token: string;
}

export interface MetricBucketPoint {
  bucket: string;
  cpu_pct_avg: number;
  ram_pct_avg: number;
  disk_pct_avg: number;
  net_rx_bps_avg: number;
  net_tx_bps_avg: number;
  sock_established_max: number;
  sock_syn_recv_max: number;
  tcp_latency_ms_avg: number | null;
  packet_loss_pct_avg: number | null;
  dns_resolve_ms_avg: number | null;
}

export interface MetricSeriesResponse {
  server_id: string;
  bucket_interval: BucketInterval;
  points: MetricBucketPoint[];
}

export interface LiveTelemetryEvent {
  event: "metric.ingested";
  server_id: string;
  slug: string;
  ts: string;
  cpu_pct: number;
  ram_pct: number;
  net_rx_bps: number;
  net_tx_bps: number;
  sock_established: number;
  tcp_latency_ms: number | null;
  packet_loss_pct: number | null;
}

export interface LiveAlertEvent {
  event: "alert.triggered" | "alert.escalated" | "alert.updated";
  alert_id: string;
  server_id: string;
  status: AlertStatus;
  severity: SeverityLevel;
  reason_codes?: string[];
  occurrence_count?: number;
}

export interface FeatureAttributionItem {
  observed: number;
  baseline_median: number;
  z_score: number;
  weight: number;
}

export interface AnomalyRecord {
  id: string;
  server_id: string;
  detected_at: string;
  detector_type: DetectorMode;
  model_version: string | null;
  anomaly_score: number;
  severity: SeverityLevel;
  reason_codes: string[];
  feature_attributions: Record<string, FeatureAttributionItem>;
  metric_snapshot: Record<string, number>;
}

export interface MLModelRecord {
  id: string;
  server_id: string;
  version: string;
  artifact_relpath: string;
  sha256_checksum: string;
  sample_count: number;
  training_metrics: Record<string, number>;
  is_active: boolean;
  trained_at: string;
}

export interface ServerModelStatusResponse {
  server_id: string;
  detector_mode: DetectorMode;
  available_samples: number;
  min_train_samples: number;
  ready_for_training: boolean;
  active_model: MLModelRecord | null;
  models: MLModelRecord[];
}

export interface AlertRecord {
  id: string;
  server_id: string;
  latest_anomaly_id: string | null;
  dedup_fingerprint: string;
  severity: SeverityLevel;
  status: AlertStatus;
  reason_codes: string[];
  incident_payload: {
    detector_type?: DetectorMode;
    model_version?: string | null;
    anomaly_score?: number;
    top_contributors?: Array<{
      feature: string;
      observed: number;
      baseline_median: number;
      z_score: number;
      weight: number;
    }>;
  };
  occurrence_count: number;
  first_triggered_at: string;
  last_triggered_at: string;
  cooldown_until: string;
  acknowledged_by: string | null;
  resolved_at: string | null;
}

export interface ResourceForecastSummary {
  metric: string;
  current_value: number;
  projected_value: number;
  slope_per_hour: number;
  trend: TrendDirection;
  threshold: number | null;
  hours_to_threshold: number | null;
}

export interface ForecastPoint {
  ts: string;
  is_forecast: boolean;
  cpu_pct: number;
  ram_pct: number;
  disk_pct: number;
  total_throughput_bps: number;
  packet_loss_pct: number;
}

export interface ServerPredictionResponse {
  server_id: string;
  status: "ok" | "insufficient_data";
  horizon_minutes: number;
  observed_buckets: number;
  min_required_buckets: number;
  summaries: ResourceForecastSummary[];
  points: ForecastPoint[];
}

export interface AssistantAnalysisResponse {
  server_id: string;
  anonymized_alias: string;
  provider: "gemini" | "deterministic_fallback";
  locale: SupportedLocale;
  focus: FocusTopic;
  risk_level: "low" | "elevated" | "high" | "critical";
  summary: string;
  probable_causes: string[];
  safe_recommendations: string[];
  reason_codes: string[];
  generated_at: string;
}

export interface AuditEntrySummary {
  id: number;
  occurred_at: string;
  actor_user_id: string | null;
  actor_role: string | null;
  action: string;
  target_type: string;
  target_id: string | null;
  details: Record<string, unknown>;
}

export interface FleetReportSummaryResponse {
  generated_at: string;
  total_servers: number;
  online_servers: number;
  open_alerts: number;
  critical_open_alerts: number;
  anomalies_last_24h: number;
  reason_code_counts: Record<string, number>;
  recent_audit_logs: AuditEntrySummary[];
}
