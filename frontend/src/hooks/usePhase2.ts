import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { apiFetch } from "../lib/api";
import type {
  AlertRecord,
  AlertStatus,
  AnomalyRecord,
  AssistantAnalysisResponse,
  FleetReportSummaryResponse,
  FocusTopic,
  ServerModelStatusResponse,
  ServerPredictionResponse,
  SeverityLevel,
  SupportedLocale,
} from "../lib/types";

export function useAnomaliesList(serverId?: string, severity?: SeverityLevel | "") {
  const params = new URLSearchParams();
  if (serverId) params.set("server_id", serverId);
  if (severity) params.set("severity", severity);
  const qs = params.toString();

  return useQuery({
    queryKey: ["anomalies", serverId ?? "all", severity ?? "all"],
    queryFn: () =>
      apiFetch<AnomalyRecord[]>(`/api/v1/anomalies${qs ? `?${qs}` : ""}`),
    refetchInterval: 15_000,
  });
}

export function useServerModelStatus(serverId: string | undefined) {
  return useQuery({
    queryKey: ["server-models", serverId],
    queryFn: () =>
      apiFetch<ServerModelStatusResponse>(`/api/v1/servers/${serverId}/models`),
    enabled: Boolean(serverId),
    refetchInterval: 15_000,
  });
}

export function useTrainServerModel() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (serverId: string) =>
      apiFetch<{ status: string; job_id: string; server_id: string }>(
        `/api/v1/servers/${serverId}/models/train`,
        { method: "POST" },
      ),
    onSuccess: (_data, serverId) => {
      void queryClient.invalidateQueries({ queryKey: ["server-models", serverId] });
    },
  });
}

export function useAlertsList(statusFilter?: AlertStatus | "", serverId?: string) {
  const params = new URLSearchParams();
  if (statusFilter) params.set("status", statusFilter);
  if (serverId) params.set("server_id", serverId);
  const qs = params.toString();

  return useQuery({
    queryKey: ["alerts", statusFilter ?? "all", serverId ?? "all"],
    queryFn: () => apiFetch<AlertRecord[]>(`/api/v1/alerts${qs ? `?${qs}` : ""}`),
    refetchInterval: 12_000,
  });
}

export function useAcknowledgeAlert() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (alertId: string) =>
      apiFetch<AlertRecord>(`/api/v1/alerts/${alertId}/acknowledge`, {
        method: "PATCH",
      }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["alerts"] });
      void queryClient.invalidateQueries({ queryKey: ["reports-summary"] });
    },
  });
}

export function useResolveAlert() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (alertId: string) =>
      apiFetch<AlertRecord>(`/api/v1/alerts/${alertId}/resolve`, {
        method: "PATCH",
      }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["alerts"] });
      void queryClient.invalidateQueries({ queryKey: ["reports-summary"] });
    },
  });
}

export function useServerPredictions(serverId: string | undefined, horizonMinutes: number) {
  return useQuery({
    queryKey: ["predictions", serverId, horizonMinutes],
    queryFn: () =>
      apiFetch<ServerPredictionResponse>(
        `/api/v1/servers/${serverId}/predictions?horizon_minutes=${horizonMinutes}`,
      ),
    enabled: Boolean(serverId),
    refetchInterval: 30_000,
  });
}

export function useAssistantAnalyze() {
  return useMutation({
    mutationFn: (payload: {
      server_id: string;
      locale: SupportedLocale;
      focus: FocusTopic;
    }) =>
      apiFetch<AssistantAnalysisResponse>("/api/v1/assistant/analyze", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
  });
}

export function useReportsSummary() {
  return useQuery({
    queryKey: ["reports-summary"],
    queryFn: () => apiFetch<FleetReportSummaryResponse>("/api/v1/reports/summary"),
    refetchInterval: 20_000,
  });
}
