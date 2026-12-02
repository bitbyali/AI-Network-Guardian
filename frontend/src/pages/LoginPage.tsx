import { Globe, Lock, Shield } from "lucide-react";
import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Navigate } from "react-router-dom";

import { useAuth } from "../hooks/useAuth";
import { ApiError } from "../lib/api";

export function LoginPage() {
  const { t, i18n } = useTranslation();
  const { user, login } = useAuth();

  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  if (user) {
    return <Navigate to="/" replace />;
  }

  const toggleLocale = () => {
    void i18n.changeLanguage(i18n.language === "fa" ? "en" : "fa");
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await login(username, password);
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.detail);
      } else {
        setError("Authentication request failed");
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen flex-col justify-center bg-obsidian-950 px-4 py-12">
      <div className="mx-auto w-full max-w-md">
        <div className="mb-6 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-gold-400/40 bg-gold-500/15 text-gold-400">
              <Shield className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-base font-bold text-slate-100">{t("brand.title")}</h1>
              <p className="text-xs text-slate-400">{t("brand.subtitle")}</p>
            </div>
          </div>

          <button
            type="button"
            onClick={toggleLocale}
            className="inline-flex items-center gap-1.5 rounded-xl border border-white/10 bg-obsidian-900 px-3 py-1.5 text-xs font-medium text-slate-200 hover:border-gold-400/40 hover:text-gold-400"
          >
            <Globe className="h-3.5 w-3.5 text-gold-400" />
            {t("topbar.switchLang")}
          </button>
        </div>

        <div className="rounded-2xl border border-white/[0.08] bg-obsidian-900/95 p-7 shadow-luxury">
          <div className="mb-6">
            <h2 className="text-lg font-semibold text-slate-100">{t("auth.heading")}</h2>
            <p className="mt-1 text-xs text-slate-400">{t("auth.subheading")}</p>
          </div>

          {error ? (
            <div className="mb-4 rounded-xl border border-rose-500/35 bg-rose-500/10 px-3.5 py-2.5 text-xs text-rose-300">
              {error}
            </div>
          ) : null}

          <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4">
            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-300">
                {t("auth.username")}
              </label>
              <input
                type="text"
                required
                minLength={3}
                autoComplete="username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                dir="ltr"
                className="w-full rounded-xl border border-white/10 bg-obsidian-950 px-3.5 py-2.5 font-mono text-sm text-slate-100 outline-none focus:border-gold-400/60"
              />
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-300">
                {t("auth.password")}
              </label>
              <input
                type="password"
                required
                minLength={8}
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                dir="ltr"
                className="w-full rounded-xl border border-white/10 bg-obsidian-950 px-3.5 py-2.5 font-mono text-sm text-slate-100 outline-none focus:border-gold-400/60"
              />
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-gold-500 px-4 py-2.5 text-sm font-semibold text-obsidian-950 transition hover:bg-gold-400 disabled:opacity-60"
            >
              <Lock className="h-4 w-4" />
              {submitting ? t("auth.signingIn") : t("auth.signIn")}
            </button>
          </form>

          <p className="mt-5 border-t border-white/[0.06] pt-4 text-[11px] leading-relaxed text-slate-400">
            {t("auth.zeroLogNotice")}
          </p>
        </div>
      </div>
    </div>
  );
}
