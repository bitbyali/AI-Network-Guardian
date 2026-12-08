export type UserRole = "admin" | "operator" | "viewer";
export type ServerStatus = "provisioning" | "online" | "degraded" | "offline";
export type BucketInterval = "10s" | "1m" | "5m" | "1h" | "6h" | "1d";
export type TimeRangeKey = "15m" | "1h" | "6h" | "24h" | "7d" | "30d";
export type SupportedLocale = "en" | "fa";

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
  vpn_type: string;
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
  vpn_type: string;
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
}

export interface MetricSeriesResponse {
  server_id: string;
  bucket_interval: BucketInterval;
  lookback_minutes?: number;
  points: MetricBucketPoint[];
}

export interface FleetMetricSeriesResponse {
  bucket_interval: BucketInterval;
  lookback_minutes: number;
  points: MetricBucketPoint[];
}

export interface LiveTelemetryEvent {
  event: "metric.ingested";
  server_id: string;
  slug: string;
  ts: string;
  cpu_pct: number;
  ram_pct: number;
  disk_pct?: number;
  net_rx_bps: number;
  net_tx_bps: number;
}

export type SseConnectionState = "connected" | "reconnecting" | "offline";

export interface ServerOutageWindow {
  id: string;
  server_id: string;
  server_alias: string | null;
  server_slug?: string | null;
  server_name?: string | null;
  started_at: string;
  resolved_at: string | null;
  duration_sec: number | null;
  effective_duration_sec?: number;
  severity: "degraded" | "offline";
  reason: string | null;
}

export interface ServerResourceMax {
  id: string;
  server_id: string;
  server_alias: string | null;
  server_slug?: string | null;
  server_name?: string | null;
  resource: "cpu_pct" | "ram_pct" | "disk_pct" | "net_throughput_bps";
  max_value: number;
  threshold_value?: number | null;
  threshold_crossed_at: string | null;
  recorded_at: string;
}

export interface FleetHealthReport {
  generated_at: string;
  total_servers: number;
  online_servers: number;
  provisioning_servers?: number;
  degraded_servers: number;
  offline_servers: number;
  total_outages: number;
  ongoing_outages: number;
  total_downtime_sec: number;
  outages: ServerOutageWindow[];
  resource_maxima: ServerResourceMax[];
}

export interface ReportThresholds {
  cpu_pct: number;
  ram_pct: number;
  disk_pct: number;
  net_spike_multiplier: number;
}

export interface ServerAnalyticalSummary {
  server_id: string;
  slug: string;
  display_name: string;
  opaque_alias: string;
  region: string;
  vpn_type: string;
  status: ServerStatus;
  last_seen_at: string | null;
  uptime_sec: number | null;
  sample_count: number;
  sla_uptime_pct: number | null;
  cpu_avg: number;
  cpu_max: number;
  ram_avg: number;
  ram_max: number;
  ram_used_mb_max: number;
  disk_avg: number;
  disk_max: number;
  load_1m_max: number;
  rx_bytes: number;
  tx_bytes: number;
  total_bytes: number;
  avg_bandwidth_bps: number;
  peak_bandwidth_bps: number;
  outage_count: number;
  ongoing_outage: boolean;
  downtime_sec: number;
  warnings: string[];
}

export interface AnalyticalReportResponse {
  generated_at: string;
  lookback_minutes: number;
  window_start: string;
  window_end: string;
  health_grade: "healthy" | "warning" | "critical" | "idle";
  total_servers: number;
  online_servers: number;
  provisioning_servers: number;
  degraded_servers: number;
  offline_servers: number;
  monitored_servers: number;
  total_samples: number;
  fleet_sla_pct: number;
  fleet_cpu_avg: number;
  fleet_cpu_max: number;
  fleet_ram_avg: number;
  fleet_ram_max: number;
  fleet_disk_avg: number;
  fleet_disk_max: number;
  total_rx_bytes: number;
  total_tx_bytes: number;
  total_traffic_bytes: number;
  fleet_avg_bandwidth_bps: number;
  fleet_peak_bandwidth_bps: number;
  total_outages: number;
  ongoing_outages: number;
  resolved_outages: number;
  total_downtime_sec: number;
  thresholds: ReportThresholds;
  servers: ServerAnalyticalSummary[];
  outages: ServerOutageWindow[];
  resource_maxima: ServerResourceMax[];
}
