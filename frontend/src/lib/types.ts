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
  started_at: string;
  resolved_at: string | null;
  duration_sec: number | null;
  severity: "degraded" | "offline";
  reason: string | null;
}

export interface ServerResourceMax {
  id: string;
  server_id: string;
  server_alias: string | null;
  resource: "cpu_pct" | "ram_pct" | "disk_pct" | "net_throughput_bps";
  max_value: number;
  threshold_crossed_at: string | null;
  recorded_at: string;
}

export interface FleetHealthReport {
  generated_at: string;
  total_servers: number;
  online_servers: number;
  degraded_servers: number;
  offline_servers: number;
  total_outages: number;
  ongoing_outages: number;
  total_downtime_sec: number;
  outages: ServerOutageWindow[];
  resource_maxima: ServerResourceMax[];
}
