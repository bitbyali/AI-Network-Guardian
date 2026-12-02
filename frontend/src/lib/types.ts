export type UserRole = "admin" | "operator" | "viewer";
export type SupportedLocale = "en" | "fa";
export type VpnType = "pasarguard" | "xray" | "wireguard" | "openvpn" | "linux";
export type ServerStatus = "provisioning" | "online" | "degraded" | "offline";
export type BucketInterval = "10s" | "1m" | "5m" | "1h";
export type SseConnectionState = "connected" | "reconnecting" | "offline";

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
