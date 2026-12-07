import { act, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { MemoryRouter, useLocation } from "react-router-dom";

import i18n from "../i18n/config";
import { AppShell } from "../components/layout/AppShell";
import { AuthProvider } from "../hooks/useAuth";
import { LiveTelemetryProvider } from "../hooks/useLiveTelemetry";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

function CurrentRoute() {
  return <span data-testid="current-route">{useLocation().pathname}</span>;
}

function renderShell(initialEntry: string = "/") {
  const qc = new QueryClient();
  return render(
    <QueryClientProvider client={qc}>
      <AuthProvider>
        <MemoryRouter initialEntries={[initialEntry]}>
          <LiveTelemetryProvider enabled={false}>
            <AppShell>
              <div data-testid="page-child">page-child</div>
              <CurrentRoute />
            </AppShell>
          </LiveTelemetryProvider>
        </MemoryRouter>
      </AuthProvider>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
    const url = String(input);
    if (url.endsWith("/api/v1/auth/me")) {
      return new Response(JSON.stringify({ detail: "Unauthorized" }), { status: 401 });
    }
    if (url.endsWith("/api/v1/alerts")) {
      return new Response(JSON.stringify([]), { status: 200 });
    }
    return new Response("{}", { status: 200 });
  });
});

afterEach(async () => {
  vi.restoreAllMocks();
  await i18n.changeLanguage("en");
});

describe("Mobile navigation drawer (LTR + RTL)", () => {
  it("shows the hamburger button on mobile, keeps the desktop sidebar, and hides the drawer by default", () => {
    renderShell();

    const menuBtn = screen.getByTestId("mobile-menu-btn");
    expect(menuBtn).toBeInTheDocument();
    expect(menuBtn).toHaveAttribute("aria-expanded", "false");
    expect(menuBtn).toHaveAttribute("aria-label", "Open navigation menu");

    // Desktop sidebar layout is preserved (hidden below lg, flex at lg and above).
    expect(screen.getByTestId("app-sidebar")).toHaveClass("lg:flex");
    expect(screen.getByTestId("page-child")).toBeInTheDocument();

    expect(screen.queryByTestId("mobile-drawer")).not.toBeInTheDocument();
    expect(screen.queryByTestId("mobile-drawer-overlay")).not.toBeInTheDocument();
  });

  it("opens the drawer on hamburger click and closes it on backdrop click", () => {
    renderShell();

    fireEvent.click(screen.getByTestId("mobile-menu-btn"));

    const drawer = screen.getByTestId("mobile-drawer");
    expect(drawer).toBeInTheDocument();
    expect(drawer).toHaveClass("translate-x-0");
    expect(drawer).not.toHaveClass("-translate-x-full");
    expect(screen.getByTestId("mobile-menu-btn")).toHaveAttribute(
      "aria-expanded",
      "true",
    );
    expect(within(drawer).getByText("Command Overview")).toBeInTheDocument();
    expect(screen.getByTestId("mobile-drawer-overlay")).toBeInTheDocument();

    fireEvent.click(screen.getByTestId("mobile-drawer-overlay"));
    expect(screen.queryByTestId("mobile-drawer")).not.toBeInTheDocument();
    expect(screen.queryByTestId("mobile-drawer-overlay")).not.toBeInTheDocument();
    expect(screen.getByTestId("mobile-menu-btn")).toHaveAttribute(
      "aria-expanded",
      "false",
    );
  });

  it("closes the drawer on the Escape key", () => {
    renderShell();

    fireEvent.click(screen.getByTestId("mobile-menu-btn"));
    expect(screen.getByTestId("mobile-drawer")).toBeInTheDocument();

    fireEvent.keyDown(document, { key: "Escape" });
    expect(screen.queryByTestId("mobile-drawer")).not.toBeInTheDocument();
  });

  it("closes the drawer and navigates when a menu link is tapped", () => {
    renderShell();

    fireEvent.click(screen.getByTestId("mobile-menu-btn"));
    const drawer = screen.getByTestId("mobile-drawer");
    fireEvent.click(within(drawer).getByText("Monitored Nodes"));

    expect(screen.getByTestId("current-route")).toHaveTextContent("/servers");
    expect(screen.queryByTestId("mobile-drawer")).not.toBeInTheDocument();
  });

  it("renders the drawer from the right and flips labels in RTL (fa)", async () => {
    await act(async () => {
      await i18n.changeLanguage("fa");
    });

    renderShell();

    const menuBtn = screen.getByTestId("mobile-menu-btn");
    expect(menuBtn).toHaveAttribute("aria-label", "باز کردن منو ناوبری");

    fireEvent.click(menuBtn);

    const drawer = screen.getByTestId("mobile-drawer");
    expect(drawer).toHaveAttribute("dir", "rtl");
    expect(drawer).toHaveClass("right-0");
    expect(drawer).toHaveClass("translate-x-0");
    expect(drawer).not.toHaveClass("translate-x-full");
    expect(within(drawer).getByText("نمای کلی فرماندهی")).toBeInTheDocument();

    fireEvent.click(screen.getByTestId("mobile-drawer-overlay"));
    expect(screen.queryByTestId("mobile-drawer")).not.toBeInTheDocument();
  });
});
