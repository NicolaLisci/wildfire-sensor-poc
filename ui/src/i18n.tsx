import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { IT } from "./i18n.it";

export { IT };
export type Lang = "it" | "en";
type Vars = Record<string, string | number>;

export function translate(lang: Lang, key: string, vars?: Vars): string {
  const s = lang === "it" ? IT[key] ?? key : key;
  return vars ? s.replace(/\{(\w+)\}/g, (_, k) => String(vars[k] ?? `{${k}}`)) : s;
}

const LOCALE: Record<Lang, string> = { it: "it-IT", en: "en-GB" };

export function fmtNum(lang: Lang, v: number, digits = 0): string {
  return new Intl.NumberFormat(LOCALE[lang], { minimumFractionDigits: digits, maximumFractionDigits: digits, useGrouping: Math.abs(v) >= 1000 ? "always" : false } as Intl.NumberFormatOptions).format(v);
}

interface Ctx {
  lang: Lang;
  setLang: (l: Lang) => void;
  t: (key: string, vars?: Vars) => string;
  n: (v: number, digits?: number) => string;
  pct: (v: number | null | undefined, digits?: number) => string;
  eur: (v: number | null | undefined) => string;
  min: (v: number | null | undefined) => string;
}

const I18n = createContext<Ctx | null>(null);

function initialLang(): Lang {
  try {
    const s = localStorage.getItem("lang");
    if (s === "it" || s === "en") return s;
  } catch {
    /* storage unavailable */
  }
  return "it";
}

export function I18nProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Lang>(initialLang);
  useEffect(() => { document.documentElement.lang = lang; }, [lang]);
  const value = useMemo<Ctx>(() => {
    const n = (v: number, d = 0) => fmtNum(lang, v, d);
    return {
      lang,
      setLang: (l) => {
        setLangState(l);
        try { localStorage.setItem("lang", l); } catch { /* ignore */ }
      },
      t: (k, vars) => translate(lang, k, vars),
      n,
      pct: (v, d = 1) => (v === null || v === undefined ? "–" : `${n(v * 100, d)}%`),
      eur: (v) => (v === null || v === undefined ? "–" : `€${n(Math.round(v))}`),
      min: (v) => (v === null || v === undefined ? "–" : `${n(v, 1)} min`),
    };
  }, [lang]);
  return <I18n.Provider value={value}>{children}</I18n.Provider>;
}

export function useI18n(): Ctx {
  const c = useContext(I18n);
  if (!c) throw new Error("useI18n outside I18nProvider");
  return c;
}
