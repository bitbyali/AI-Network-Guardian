import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { useQueryClient } from "@tanstack/react-query";

import { refreshAuthSession } from "../lib/api";
import type {
  LiveAlertEvent,
  LiveTelemetryEvent,
  ServerRecord,
  SseConnectionState,
} from "../lib/types";
import { registerLogoutCleanup } from "./useAuth";

const MAX_RECENT_FEED = 30;
const RECONNECT_BASE_MS = 2500;
const RECONNECT_MAX_MS = 30000;

export interface LiveTelemetryState {
  connectionState: SseConnectionState;
  recentEvents: LiveTelemetryEvent[];
  latestByServer: Record<string, LiveTelemetryEvent>;
  lastAlertEvent: LiveAlertEvent | null;
  disconnect: () => void;
}

export function useLiveTelemetryStream(enabled: boolean): LiveTelemetryState {
  const [connectionState, setConnectionState] = useState<SseConnectionState>("offline");
  const [recentEvents, setRecentEvents] = useState<LiveTelemetryEvent[]>([]);
  const [latestByServer, setLatestByServer] = useState<Record<string, LiveTelemetryEvent>>({});
  const [lastAlertEvent, setLastAlertEvent] = useState<LiveAlertEvent | null>(null);
  const queryClient = useQueryClient();

  const esRef = useRef<EventSource | null>(null);
  const reconnectTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const attemptRef = useRef<number>(0);
  const epochRef = useRef<number>(0);

  const teardown = useCallback((clearBuffered: boolean) => {
    epochRef.current += 1;
    attemptRef.current = 0;

    if (reconnectTimerRef.current !== null) {
      clearTimeout(reconnectTimerRef.current);
      reconnectTimerRef.current = null;
    }

    if (esRef.current !== null) {
      esRef.current.close();
      esRef.current = null;
    }

    setConnectionState("offline");
    if (clearBuffered) {
      setRecentEvents([]);
      setLatestByServer({});
      setLastAlertEvent(null);
    }
  }, []);

  useEffect(() => {
    return registerLogoutCleanup(() => teardown(true));
  }, [teardown]);

  useEffect(() => {
    if (!enabled || typeof EventSource === "undefined") {
      teardown(!enabled);
      return;
    }

    const myEpoch = ++epochRef.current;

    const connect = () => {
      if (epochRef.current !== myEpoch) {
        return;
      }

      if (esRef.current !== null) {
        esRef.current.close();
        esRef.current = null;
      }

      setConnectionState(attemptRef.current > 0 ? "reconnecting" : "offline");
      const es = new EventSource("/api/v1/stream/events", { withCredentials: true });
      esRef.current = es;

      es.onopen = () => {
        if (epochRef.current !== myEpoch) {
          es.close();
          return;
        }
        attemptRef.current = 0;
        setConnectionState("connected");
      };

      const handleTelemetry = (evt: MessageEvent) => {
        if (epochRef.current !== myEpoch) {
          return;
        }
        try {
          const parsed = JSON.parse(evt.data) as LiveTelemetryEvent;
          if (parsed.event !== "metric.ingested") {
            return;
          }
          setConnectionState("connected");
          setRecentEvents((prev) => [parsed, ...prev].slice(0, MAX_RECENT_FEED));
          setLatestByServer((prev) => ({ ...prev, [parsed.server_id]: parsed }));

          queryClient.setQueryData<ServerRecord[]>(["servers"], (old) => {
            if (!old) {
              return old;
            }
            return old.map((srv) =>
              srv.id === parsed.server_id
                ? { ...srv, status: "online", last_seen_at: parsed.ts }
                : srv,
            );
          });
        } catch {
          // Ignore non-JSON keepalive frames
        }
      };

      const handleAlert = (evt: MessageEvent) => {
        if (epochRef.current !== myEpoch) {
          return;
        }
        try {
          const parsed = JSON.parse(evt.data) as LiveAlertEvent;
          setConnectionState("connected");
          setLastAlertEvent(parsed);
          void queryClient.invalidateQueries({ queryKey: ["alerts"] });
          void queryClient.invalidateQueries({ queryKey: ["anomalies"] });
          void queryClient.invalidateQueries({ queryKey: ["reports-summary"] });
        } catch {
          // Ignore malformed event
        }
      };

      es.addEventListener("telemetry", handleTelemetry as EventListener);
      es.addEventListener("alert", handleAlert as EventListener);

      es.onerror = () => {
        es.close();
        if (esRef.current === es) {
          esRef.current = null;
        }
        if (epochRef.current !== myEpoch) {
          return;
        }

        setConnectionState("reconnecting");
        attemptRef.current += 1;
        const delay = Math.min(
          RECONNECT_BASE_MS * 2 ** Math.min(attemptRef.current - 1, 4),
          RECONNECT_MAX_MS,
        );

        reconnectTimerRef.current = setTimeout(() => {
          reconnectTimerRef.current = null;
          if (epochRef.current !== myEpoch) {
            return;
          }
          void (async () => {
            await refreshAuthSession();
            if (epochRef.current === myEpoch) {
              connect();
            }
          })();
        }, delay);
      };
    };

    connect();

    return () => {
      teardown(false);
    };
  }, [enabled, queryClient, teardown]);

  const disconnect = useCallback(() => teardown(true), [teardown]);

  return useMemo(
    () => ({
      connectionState,
      recentEvents,
      latestByServer,
      lastAlertEvent,
      disconnect,
    }),
    [connectionState, recentEvents, latestByServer, lastAlertEvent, disconnect],
  );
}

const LiveTelemetryContext = createContext<LiveTelemetryState | undefined>(undefined);

export function LiveTelemetryProvider({
  enabled,
  children,
}: {
  enabled: boolean;
  children: ReactNode;
}) {
  const stream = useLiveTelemetryStream(enabled);
  return (
    <LiveTelemetryContext.Provider value={stream}>
      {children}
    </LiveTelemetryContext.Provider>
  );
}

export function useLiveTelemetry(): LiveTelemetryState {
  const ctx = useContext(LiveTelemetryContext);
  if (!ctx) {
    throw new Error("useLiveTelemetry must be used inside LiveTelemetryProvider");
  }
  return ctx;
}
