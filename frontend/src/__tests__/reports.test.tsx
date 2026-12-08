import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import i18n from "../i18n/config";
import {
  buildHumanTelegramReport,
  buildPlainLanguageInsight,
  formatHumanDuration,
} from "../lib/reportExporters";
import type { AnalyticalReportResponse } from "../lib/types";
import { ReportsPage } from "../pages/ReportsPage";

// Polyfill ResizeObserver for Recharts ResponsiveContainer in jsdom
class MockResizeObserver {
  observe() {}
  unobserve() {}
  disconnect() {}
}

const sampleReport: AnalyticalReportResponse = {
  generated_at: "2026-12-08T20:30:00Z",
  lookback_minutes: 1440,
  window_start: "2026-12-07T20:30:00Z",
  window_end: "2026-12-08T20:30:00Z",
  health_grade: "healthy",
  total_servers: 2,
  online_servers: 1,
  provisioning_servers: 1,
  degraded_servers: 0,
  offline_servers: 0,
  monitored_servers: 1,
  total_samples: 8640,
  fleet_sla_pct: 99.95,
  fleet_cpu_avg: 4.2,
  fleet_cpu_max: 18.7,
  fleet_ram_avg: 38.4,
  fleet_ram_max: 49.1,
  fleet_disk_avg: 22.0,
  fleet_disk_max: 22.5,
  total_rx_bytes: 2_147_483_648,
  total_tx_bytes: 3_221_225_472,
  total_traffic_bytes: 5_368_709_120,
  fleet_avg_bandwidth_bps: 62_137,
  fleet_peak_bandwidth_bps: 4_500_000,
  total_outages: 0,
  ongoing_outages: 0,
  resolved_outages: 0,
  total_downtime_sec: 0,
  thresholds: {
    cpu_pct: 90,
    ram_pct: 90,
    disk_pct: 90,
    net_spike_multiplier: 1.5,
  },
  servers: [
    {
      server_id: "fc7cb8cb-2833-4143-8c0c-86b2c918ef6a",
      slug: "node-tyler",
      display_name: "Node Tyler Main",
      opaque_alias: "node-eu-7a3b91",
      region: "eu",
      vpn_type: "pasarguard",
      status: "online",
      last_seen_at: "2026-12-08T20:29:55Z",
      uptime_sec: 240_000,
      sample_count: 8640,
      sla_uptime_pct: 99.95,
      cpu_avg: 4.2,
      cpu_max: 18.7,
      ram_avg: 38.4,
      ram_max: 49.1,
      ram_used_mb_max: 960,
      disk_avg: 22.0,
      disk_max: 22.5,
      load_1m_max: 0.48,
      rx_bytes: 2_147_483_648,
      tx_bytes: 3_221_225_472,
      total_bytes: 5_368_709_120,
      avg_bandwidth_bps: 62_137,
      peak_bandwidth_bps: 4_500_000,
      outage_count: 0,
      ongoing_outage: false,
      downtime_sec: 0,
      warnings: [],
    },
    {
      server_id: "11111111-2222-3333-4444-555555555555",
      slug: "mizban-online",
      display_name: "Node Mizban",
      opaque_alias: "node-eu-998877",
      region: "ir",
      vpn_type: "xray",
      status: "provisioning",
      last_seen_at: null,
      uptime_sec: null,
      sample_count: 0,
      sla_uptime_pct: null,
      cpu_avg: 0,
      cpu_max: 0,
      ram_avg: 0,
      ram_max: 0,
      ram_used_mb_max: 0,
      disk_avg: 0,
      disk_max: 0,
      load_1m_max: 0,
      rx_bytes: 0,
      tx_bytes: 0,
      total_bytes: 0,
      avg_bandwidth_bps: 0,
      peak_bandwidth_bps: 0,
      outage_count: 0,
      ongoing_outage: false,
      downtime_sec: 0,
      warnings: [],
    },
  ],
  outages: [],
  resource_maxima: [
    {
      id: "aaaa1111-2222-3333-4444-555555555555",
      server_id: "fc7cb8cb-2833-4143-8c0c-86b2c918ef6a",
      server_alias: "node-eu-7a3b91",
      server_slug: "node-tyler",
      server_name: "Node Tyler Main",
      resource: "cpu_pct",
      max_value: 18.7,
      threshold_value: 90,
      threshold_crossed_at: null,
      recorded_at: "2026-12-08T19:00:00Z",
    },
  ],
};

describe("Analytical Reports Page & Exporters", () => {
  beforeEach(() => {
    vi.stubGlobal("ResizeObserver", MockResizeObserver);
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("formats durations, plain-language insights, and human-readable Telegram text clearly", () => {
    expect(formatHumanDuration(0, "fa")).toBe("بدون قطعی");
    expect(formatHumanDuration(3720, "fa")).toContain("ساعت");
    expect(formatHumanDuration(3720, "en")).toBe("1h 2m");

    const faInsight = buildPlainLanguageInsight(sampleReport, "۲۴ ساعت", "fa");
    expect(faInsight).toContain("99.95%");
    expect(faInsight).toContain("5.0 GB");

    const tgText = buildHumanTelegramReport(sampleReport, "۲۴ ساعت", "fa");
    expect(tgText).toContain("Node Tyler Main (node-tyler)");
    expect(tgText).toContain("Node Mizban (mizban-online)");
    expect(tgText).not.toContain("node-eu-7a3b91");
  });

  it("renders human-friendly ReportsPage with KPIs, real server names, and export controls", async () => {
    await act(async () => {
      await i18n.changeLanguage("fa");
    });

    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/api/v1/reports/summary")) {
        return new Response(JSON.stringify(sampleReport), { status: 200 });
      }
      if (url.includes("/api/v1/servers/fleet/metrics")) {
        return new Response(
          JSON.stringify({ bucket_interval: "1h", lookback_minutes: 1440, points: [] }),
          { status: 200 },
        );
      }
      if (url.endsWith("/api/v1/servers")) {
        return new Response(JSON.stringify([]), { status: 200 });
      }
      return new Response("{}", { status: 200 });
    });

    const qc = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });

    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <ReportsPage />
        </MemoryRouter>
      </QueryClientProvider>,
    );

    await waitFor(() => {
      expect(screen.getAllByText("Node Tyler Main").length).toBeGreaterThan(0);
    });

    expect(screen.getAllByText("99.95%").length).toBeGreaterThan(0);
    expect(screen.getAllByText("5.0 GB").length).toBeGreaterThan(0);
    expect(screen.getByText("دانلود اکسل (.xlsx)")).toBeInTheDocument();
    expect(screen.getByText("دانلود CSV")).toBeInTheDocument();
    expect(screen.getByText("چاپ / ذخیره PDF")).toBeInTheDocument();

    // Toggle Telegram JSON tab
    fireEvent.click(screen.getByText("ساختار JSON (ربات خودکار)"));
    expect(screen.getByText(/sla_uptime_pct/)).toBeInTheDocument();
  });
});
