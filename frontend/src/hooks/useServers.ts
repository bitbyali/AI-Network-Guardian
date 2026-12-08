import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { apiFetch } from "../lib/api";
import type {
  AnalyticalReportResponse,
  BucketInterval,
  FleetHealthReport,
  FleetMetricSeriesResponse,
  MetricSeriesResponse,
  ServerCreatePayload,
  ServerProvisionedResponse,
  ServerOutageWindow,
  ServerRecord,
  ServerResourceMax,
} from "../lib/types";

export function useServersList() {
  return useQuery({
    queryKey: ["servers"],
    queryFn: () => apiFetch<ServerRecord[]>("/api/v1/servers"),
    refetchInterval: 30_000,
  });
}

export function useServerDetail(serverId: string | undefined) {
  return useQuery({
    queryKey: ["servers", serverId],
    queryFn: () => apiFetch<ServerRecord>(`/api/v1/servers/${serverId}`),
    enabled: Boolean(serverId),
    refetchInterval: 15_000,
  });
}

export function useServerMetrics(
  serverId: string | undefined,
  bucket: BucketInterval,
  lookbackMinutes = 60,
) {
  return useQuery({
    queryKey: ["server-metrics", serverId, bucket, lookbackMinutes],
    queryFn: () =>
      apiFetch<MetricSeriesResponse>(
        `/api/v1/servers/${serverId}/metrics?bucket=${bucket}&lookback_minutes=${lookbackMinutes}`,
      ),
    enabled: Boolean(serverId),
    refetchInterval: lookbackMinutes <= 60 ? 10_000 : 30_000,
  });
}

export function useFleetMetrics(bucket: BucketInterval, lookbackMinutes = 60) {
  return useQuery({
    queryKey: ["fleet-metrics", bucket, lookbackMinutes],
    queryFn: () =>
      apiFetch<FleetMetricSeriesResponse>(
        `/api/v1/servers/fleet/metrics?bucket=${bucket}&lookback_minutes=${lookbackMinutes}`,
      ),
    refetchInterval: lookbackMinutes <= 60 ? 15_000 : 30_000,
  });
}

export function useRegisterServer() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: ServerCreatePayload) =>
      apiFetch<ServerProvisionedResponse>("/api/v1/servers", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["servers"] });
    },
  });
}

export function useRotateServerSecret() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (serverId: string) =>
      apiFetch<ServerProvisionedResponse>(`/api/v1/servers/${serverId}/rotate-secret`, {
        method: "POST",
      }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["servers"] });
    },
  });
}

export function useDeleteServer() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (serverId: string) =>
      apiFetch<void>(`/api/v1/servers/${serverId}`, {
        method: "DELETE",
      }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["servers"] });
      void queryClient.invalidateQueries({ queryKey: ["fleet-metrics"] });
      void queryClient.invalidateQueries({ queryKey: ["reports"] });
    },
  });
}

export function useAnalyticalReport(lookbackMinutes = 1440, serverId?: string) {
  const params = new URLSearchParams({
    lookback_minutes: String(lookbackMinutes),
  });
  if (serverId && serverId !== "all") {
    params.set("server_id", serverId);
  }
  return useQuery({
    queryKey: ["reports", "summary", lookbackMinutes, serverId ?? "all"],
    queryFn: () =>
      apiFetch<AnalyticalReportResponse>(`/api/v1/reports/summary?${params.toString()}`),
    refetchInterval: 30_000,
  });
}

export function useFleetHealthReport() {
  return useQuery({
    queryKey: ["reports", "fleet-health"],
    queryFn: () => apiFetch<FleetHealthReport>("/api/v1/reports/telegram/fleet-health"),
    refetchInterval: 30_000,
  });
}

export function useOutages() {
  return useQuery({
    queryKey: ["reports", "outages"],
    queryFn: () =>
      apiFetch<ServerOutageWindow[]>("/api/v1/reports/outages"),
    refetchInterval: 30_000,
  });
}

export function useResourceMaxima() {
  return useQuery({
    queryKey: ["reports", "resource-maxima"],
    queryFn: () =>
      apiFetch<ServerResourceMax[]>("/api/v1/reports/resource-maxima"),
    refetchInterval: 30_000,
  });
}
