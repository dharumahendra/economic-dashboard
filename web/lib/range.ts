export type RangeOption<V extends string = string> = {
  value: V;
  label: string;
  /** null keeps the whole series. */
  months: number | null;
};

export const YEAR_RANGES = [
  { value: "5y", label: "5 tahun", months: 60 },
  { value: "10y", label: "10 tahun", months: 120 },
  { value: "20y", label: "20 tahun", months: 240 },
  { value: "all", label: "Semua", months: null },
] as const satisfies readonly RangeOption[];

export const SHORT_YEAR_RANGES = [
  { value: "3y", label: "3 tahun", months: 36 },
  { value: "5y", label: "5 tahun", months: 60 },
  { value: "all", label: "Semua", months: null },
] as const satisfies readonly RangeOption[];

export const MONTH_RANGES = [
  { value: "1y", label: "1 tahun", months: 12 },
  { value: "3y", label: "3 tahun", months: 36 },
  { value: "all", label: "Semua", months: null },
] as const satisfies readonly RangeOption[];

export const RATE_RANGES = [
  { value: "1m", label: "1 bulan", months: 1 },
  { value: "3m", label: "3 bulan", months: 3 },
  { value: "6m", label: "6 bulan", months: 6 },
  { value: "1y", label: "1 tahun", months: 12 },
  { value: "5y", label: "5 tahun", months: 60 },
  { value: "all", label: "Semua", months: null },
] as const satisfies readonly RangeOption[];

export function monthsFor(options: readonly RangeOption[], value: string) {
  return options.find((option) => option.value === value)?.months ?? null;
}

/**
 * Keeps the points within `months` of the newest point. Anchoring on the data
 * instead of today keeps short ranges populated when a feed falls behind.
 */
export function withinRange<T>(
  items: T[],
  getTime: (item: T) => number,
  months: number | null,
): T[] {
  if (months === null || items.length === 0) return items;

  const latest = items.reduce(
    (max, item) => Math.max(max, getTime(item)),
    -Infinity,
  );
  const cutoff = new Date(latest);
  cutoff.setMonth(cutoff.getMonth() - months);

  return items.filter((item) => getTime(item) >= cutoff.getTime());
}
