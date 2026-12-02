import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { apiFetch } from "../lib/api";
import type {
  BucketInterval,
  MetricSeriesResponse,
  ServerCreatePayload,
  ServerProvisionedResponse,
  ServerRecord,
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
    refetchInterval: 10_000,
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
