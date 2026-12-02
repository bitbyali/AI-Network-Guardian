import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";

import { apiFetch, setCsrfToken } from "../lib/api";
import type { AuthSessionResponse, UserProfile } from "../lib/types";

type LogoutCleanupFn = () => void;
const logoutListeners = new Set<LogoutCleanupFn>();

export function registerLogoutCleanup(fn: LogoutCleanupFn): () => void {
  logoutListeners.add(fn);
  return () => {
    logoutListeners.delete(fn);
  };
}

interface AuthContextValue {
  user: UserProfile | null;
  isLoading: boolean;
  isAdmin: boolean;
  isOperatorOrAdmin: boolean;
  login: (username: string, password: string) => Promise<UserProfile>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const queryClient = useQueryClient();
  const { i18n } = useTranslation();

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const profile = await apiFetch<UserProfile>("/api/v1/auth/me");
        if (!cancelled) {
          setUser(profile);
        }
      } catch {
        if (!cancelled) {
          setUser(null);
        }
      } finally {
        if (!cancelled) {
          setIsLoading(false);
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const login = useCallback(
    async (username: string, password: string): Promise<UserProfile> => {
      const session = await apiFetch<AuthSessionResponse>("/api/v1/auth/login", {
        method: "POST",
        body: JSON.stringify({ username, password }),
      });
      setCsrfToken(session.csrf_token);
      setUser(session.user);
      if (
        !window.localStorage.getItem("ainguard_locale") &&
        session.user.preferred_locale
      ) {
        await i18n.changeLanguage(session.user.preferred_locale);
      }
      return session.user;
    },
    [i18n],
  );

  const logout = useCallback(async (): Promise<void> => {
    // Synchronously close active SSE streams & timers BEFORE clearing session state
    for (const cleanup of logoutListeners) {
      cleanup();
    }
    try {
      await apiFetch<void>("/api/v1/auth/logout", { method: "POST" }, false);
    } catch {
      // Proceed with local state cleanup even if network already dropped
    } finally {
      setCsrfToken(null);
      setUser(null);
      queryClient.clear();
    }
  }, [queryClient]);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      isLoading,
      isAdmin: user?.role === "admin",
      isOperatorOrAdmin: user?.role === "admin" || user?.role === "operator",
      login,
      logout,
    }),
    [user, isLoading, login, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}
