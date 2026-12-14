import { formatInTimeZone } from "date-fns-tz";
import { id } from "date-fns/locale";

const LOCALE = "id-ID";

export function formatNumber(value: number, fractionDigits = 0) {
  return new Intl.NumberFormat(LOCALE, {
    minimumFractionDigits: fractionDigits,
    maximumFractionDigits: fractionDigits,
  }).format(value);
}

/** Axis ticks: whole numbers stay whole, fractional steps keep one decimal. */
export function formatTick(value: number) {
  return formatNumber(value, Number.isInteger(value) ? 0 : 1);
}

/** 2,37% */
export function formatPercent(value: number, fractionDigits = 2) {
  return `${formatNumber(value, fractionDigits)}%`;
}

/** Rp16.804 */
export function formatRupiah(value: number) {
  return `Rp${formatNumber(value)}`;
}

/** US$1,44 triliun */
export function formatUsdLong(value: number) {
  if (value >= 1e12) return `US$${formatNumber(value / 1e12, 2)} triliun`;
  return `US$${formatNumber(value / 1e9, 1)} miliar`;
}

/** Axis ticks: 1,4 T (triliun) or 850 M (miliar). */
export function formatUsdShort(value: number) {
  if (value >= 1e12) return `${formatNumber(value / 1e12, 1)} T`;
  return `${formatNumber(value / 1e9, 0)} M`;
}

/**
 * Formats in Jakarta time so server and browser render the same string,
 * whatever timezone either one runs in.
 */
export function formatDate(
  date: Date | string | number,
  pattern = "d MMMM yyyy",
) {
  return formatInTimeZone(date, "Asia/Jakarta", pattern, { locale: id });
}
