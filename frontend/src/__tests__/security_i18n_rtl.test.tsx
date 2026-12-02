import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { RtlSafeChartContainer } from "../components/charts/RtlSafeChartContainer";
import { AuthProvider, useAuth } from "../hooks/useAuth";
import { LiveTelemetryProvider, useLiveTelemetry } from "../hooks/useLiveTelemetry";
import i18n from "../i18n/config";
import { formatTimestamp } from "../i18n/formatters";
import { apiFetch, setCsrfToken } from "../lib/api";

class MockEventSource {
  static instances: MockEventSource[] = [];
  readonly url: string;
  readonly withCredentials: boolean;
  closed = false;
  onopen: (() => void) | null = null;
  onerror: (() => void) | null = null;
  private listeners = new Map<string, Set<EventListener>>();

  constructor(url: string, init?: EventSourceInit) {
    this.url = url;
    this.withCredentials = Boolean(init?.withCredentials);
    MockEventSource.instances.push(this);
  }

  addEventListener(type: string, listener: EventListener) {
    if (!this.listeners.has(type)) {
      this.listeners.set(type, new Set());
    }
    this.listeners.get(type)?.add(listener);
  }

  emit(type: string, payload: unknown) {
    const evt = new MessageEvent(type, { data: JSON.stringify(payload) });
    for (const listener of this.listeners.get(type) ?? []) {
      listener(evt);
    }
  }

  close = vi.fn(() => {
    this.closed = true;
  });
}

describe("Milestone 3 & 5 — Security, Bilingual RTL/Jalali, LTR Charts & Live SSE", () => {
  beforeEach(() => {
    MockEventSource.instances = [];
    vi.stubGlobal("EventSource", MockEventSource);
    window.localStorage.clear();
    window.sessionStorage.clear();
    setCsrfToken(null);
  });

  afterEach(() => {
    vi.restoreAllMocks();
    vi.useRealTimers();
  });

  it("never stores tokens in Web Storage and injects X-CSRF-Token on state-mutating requests", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = String(input);
      if (url.endsWith("/api/v1/auth/me")) {
        return new Response(JSON.stringify({ detail: "Unauthorized" }), { status: 401 });
      }
      if (url.endsWith("/api/v1/auth/refresh")) {
        return new Response(JSON.stringify({ detail: "No refresh" }), { status: 401 });
      }
      if (url.endsWith("/api/v1/auth/login")) {
        return new Response(
          JSON.stringify({
            user: {
              id: "11111111-1111-1111-1111-111111111111",
              username: "admin",
              email: "admin@ainguard.local",
              role: "admin",
              preferred_locale: "en",
              is_active: true,
              last_login_at: null,
              created_at: "2026-12-02T12:00:00Z",
            },
            csrf_token: "csrf_test_token_abc123",
          }),
          { status: 200 },
        );
      }
      if (url.endsWith("/api/v1/servers") && init?.method === "POST") {
        const hdrs = new Headers(init.headers);
        expect(init.credentials).toBe("include");
        expect(hdrs.get("X-CSRF-Token")).toBe("csrf_test_token_abc123");
        return new Response(JSON.stringify({ ok: true }), { status: 201 });
      }
      return new Response("{}", { status: 200 });
    });

    let triggerLogin!: () => Promise<void>;
    function Harness() {
      const { login } = useAuth();
      triggerLogin = async () => {
        await login("admin", "ChangeMe!Admin2026#Secure");
      };
      return <div>auth-harness</div>;
    }

    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <AuthProvider>
          <Harness />
        </AuthProvider>
      </QueryClientProvider>,
    );

    await act(async () => {
      await triggerLogin();
    });

    const allLocalKeys = Object.keys(window.localStorage);
    for (const key of allLocalKeys) {
      expect(key).not.toMatch(/token|jwt|auth|refresh/i);
    }
    expect(Object.keys(window.sessionStorage)).toHaveLength(0);

    await apiFetch("/api/v1/servers", {
      method: "POST",
      body: JSON.stringify({ slug: "de-fra-01" }),
    });
    expect(fetchSpy).toHaveBeenCalled();
  });

  it("localizes machine-readable reason_codes in FA/EN and keeps chart canvas LTR in RTL mode", async () => {
    await act(async () => {
      await i18n.changeLanguage("fa");
    });

    expect(document.documentElement.dir).toBe("rtl");
    expect(document.documentElement.lang).toBe("fa");
    expect(document.documentElement.style.getPropertyValue("--font-ui")).toContain("Vazirmatn");
    expect(i18n.t("reasons.SYN_RECV_SURGE")).toContain("SYN_RECV");
    expect(i18n.t("reasons.PACKET_LOSS_SPIKE")).toContain("اتلاف بسته");

    const jalaliFormatted = formatTimestamp("2026-12-02T12:00:00Z", "fa", "dateTime");
    expect(jalaliFormatted).toMatch(/۱۴۰۵|1405/);

    render(
      <RtlSafeChartContainer title="نمودار مصرف پردازنده">
        <div>chart-inner</div>
      </RtlSafeChartContainer>,
    );

    const canvas = screen.getByTestId("ltr-chart-canvas");
    expect(canvas).toHaveAttribute("dir", "ltr");

    await act(async () => {
      await i18n.changeLanguage("en");
    });
    expect(document.documentElement.dir).toBe("ltr");
    expect(i18n.t("reasons.SYN_RECV_SURGE")).toBe("TCP SYN_RECV Surge");
  });

  it("processes live `event: alert` SSE frames and tears down EventSource + timers on logout", async () => {
    vi.useFakeTimers();

    const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith("/api/v1/auth/me")) {
        return new Response(
          JSON.stringify({
            id: "11111111-1111-1111-1111-111111111111",
            username: "admin",
            email: "admin@ainguard.local",
            role: "admin",
            preferred_locale: "en",
            is_active: true,
            last_login_at: null,
            created_at: "2026-12-02T12:00:00Z",
          }),
          { status: 200 },
        );
      }
      if (url.endsWith("/api/v1/auth/logout")) {
        return new Response(null, { status: 204 });
      }
      return new Response("{}", { status: 200 });
    });

    let doLogout!: () => Promise<void>;

    function StreamConsumer() {
      const { user, logout } = useAuth();
      doLogout = logout;
      return (
        <LiveTelemetryProvider enabled={Boolean(user)}>
          <InnerStatus />
        </LiveTelemetryProvider>
      );
    }

    function InnerStatus() {
      const { connectionState, lastAlertEvent } = useLiveTelemetry();
      return (
        <div>
          <span data-testid="sse-state">{connectionState}</span>
          <span data-testid="last-alert">{lastAlertEvent?.alert_id ?? "none"}</span>
        </div>
      );
    }

    const qc = new QueryClient();
    const { unmount } = render(
      <QueryClientProvider client={qc}>
        <AuthProvider>
          <StreamConsumer />
        </AuthProvider>
      </QueryClientProvider>,
    );

    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
    });

    expect(MockEventSource.instances).toHaveLength(1);
    const es = MockEventSource.instances[0];

    act(() => {
      es.emit("alert", {
        event: "alert.triggered",
        alert_id: "alert-live-001",
        server_id: "srv-1",
        status: "open",
        severity: "critical",
      });
    });
    expect(screen.getByTestId("last-alert")).toHaveTextContent("alert-live-001");

    act(() => {
      es.onerror?.();
    });
    expect(es.close).toHaveBeenCalledTimes(1);

    await act(async () => {
      await doLogout();
    });

    await act(async () => {
      vi.advanceTimersByTime(60_000);
    });

    expect(MockEventSource.instances).toHaveLength(1);
    const refreshCalls = fetchMock.mock.calls.filter(([u]) =>
      String(u).endsWith("/api/v1/auth/refresh"),
    );
    expect(refreshCalls).toHaveLength(0);

    unmount();
  });
});
