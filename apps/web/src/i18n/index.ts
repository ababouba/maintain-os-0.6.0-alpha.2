import { ar } from "./ar";
import { en, type Dict, type Key } from "./en";
import { zh } from "./zh";

export const LOCALES = ["en", "zh", "ar"] as const;
export type Locale = (typeof LOCALES)[number];
export type { Key };

export const DICTS: Record<Locale, Dict> = { en, zh, ar };
export const LOCALE_LABEL: Record<Locale, string> = { en: "English", zh: "简体中文", ar: "العربية" };
const INTL_TAG: Record<Locale, string> = { en: "en-US", zh: "zh-CN", ar: "ar" };

export const dirOf = (l: Locale) => (l === "ar" ? "rtl" : "ltr");
export const isLocale = (v: unknown): v is Locale => typeof v === "string" && (LOCALES as readonly string[]).includes(v);

// ICU-lite: {name} placeholders. Placeholder parity is checked by tools/i18n-check.mjs.
export function t(locale: Locale, key: Key, params?: Record<string, string | number>): string {
  let s = DICTS[locale][key] ?? en[key] ?? key;
  if (params) for (const [k, v] of Object.entries(params)) s = s.replaceAll(`{${k}}`, String(v));
  return s;
}

export function dynKey(prefix: string, v: string): Key {
  return `${prefix}.${v}` as Key;
}

export function fmtDate(locale: Locale, d: Date | string | null | undefined, withTime = true): string {
  if (!d) return "—";
  const date = typeof d === "string" ? new Date(d) : d;
  return new Intl.DateTimeFormat(INTL_TAG[locale], {
    dateStyle: "medium",
    ...(withTime ? { timeStyle: "short" } : {}),
    timeZone: "UTC",
  }).format(date);
}

export function fmtNum(locale: Locale, n: number | null | undefined, digits = 1): string {
  if (n === null || n === undefined || Number.isNaN(n)) return "—";
  return new Intl.NumberFormat(INTL_TAG[locale], { maximumFractionDigits: digits }).format(n);
}

export function negotiate(acceptLanguage: string | null | undefined): Locale {
  const h = (acceptLanguage ?? "").toLowerCase();
  if (h.startsWith("zh")) return "zh";
  if (h.startsWith("ar")) return "ar";
  return "en";
}
