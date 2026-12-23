import i18n from "i18next";
import { initReactI18next } from "react-i18next";

import bn from "@/shared/i18n/bn.json";
import en from "@/shared/i18n/en.json";

void i18n.use(initReactI18next).init({
  resources: {
    en: { translation: en },
    bn: { translation: bn },
  },
  lng: "en",
  fallbackLng: "en",
  keySeparator: false,
  interpolation: { escapeValue: false },
});

export default i18n;
