import type { SupportedLocale } from "./types";

const LOCALE_STORAGE_KEY = "ainguard_locale";

export function getSavedLocale(): SupportedLocale {
  try {
    const val = window.localStorage.getItem(LOCALE_STORAGE_KEY);
    if (val === "fa" || val === "en") {
      return val;
    }
  } catch {
    // Ignore storage access errors in restricted contexts
  }
  return "en";
}

export function applyDocumentDirection(locale: SupportedLocale): void {
  const dir = locale === "fa" ? "rtl" : "ltr";
  const root = document.documentElement;
  root.lang = locale;
  root.dir = dir;
  root.style.setProperty(
    "--font-ui",
    locale === "fa"
      ? '"Vazirmatn", "Inter", Tahoma, sans-serif'
      : '"Inter", system-ui, -apple-system, sans-serif',
  );

  try {
    window.localStorage.setItem(LOCALE_STORAGE_KEY, locale);
  } catch {
    // Ignore storage errors
  }
}

export function isSyntheticServerSlug(slug: string): boolean {
  return slug.toLowerCase().startsWith("sim-dev-");
}
