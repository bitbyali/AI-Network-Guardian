import i18n from "i18next";
import { initReactI18next } from "react-i18next";

import en from "./en.json";
import fa from "./fa.json";
import { applyDocumentDirection, getSavedLocale } from "../lib/direction";
import type { SupportedLocale } from "../lib/types";

const initialLocale = getSavedLocale();
applyDocumentDirection(initialLocale);

void i18n.use(initReactI18next).init({
  resources: {
    en: { translation: en },
    fa: { translation: fa },
  },
  lng: initialLocale,
  fallbackLng: "en",
  interpolation: {
    escapeValue: false,
  },
});

i18n.on("languageChanged", (lng) => {
  const normalized: SupportedLocale = lng === "fa" ? "fa" : "en";
  applyDocumentDirection(normalized);
});

export default i18n;
