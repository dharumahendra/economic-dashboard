import { ifMigrated } from "@/lib/if-migrated";
import { prisma } from "@/lib/prisma";
import { formatDate, formatNumber, formatPercent } from "@/lib/format";

export type RevisionVersion = {
  knownFrom: string;
  estimated: boolean;
  value: number;
  text: string;
};

export type RevisedPeriod = { key: string; label: string; versions: RevisionVersion[] };

export type RevisedSeries = {
  id: string;
  name: string;
  unit: string;
  periods: RevisedPeriod[];
  /** Key of the period whose figure moved the most, relative to its current value. */
  mostRevised: string;
};

const PERIOD_PATTERNS: Record<string, string> = { annual: "yyyy", monthly: "MMMM yyyy" };

function formatValue(value: number, unit: string) {
  if (unit === "%") return formatPercent(value);
  if (unit === "USD") return `US$${formatNumber(value / 1e9, 1)} miliar`;
  return `${formatNumber(value, 2)} ${unit}`;
}

function spread({ versions }: RevisedPeriod) {
  const values = versions.map((version) => version.value);
  return (Math.max(...values) - Math.min(...values)) / Math.abs(values[values.length - 1] || 1);
}

/** Published figures that visibly changed later, newest period first. */
export async function getRevisions(): Promise<RevisedSeries[]> {
  const [rows, series] = await Promise.all([
    ifMigrated(
      prisma.observationRevision.findMany({
        orderBy: [{ seriesId: "asc" }, { periodStart: "desc" }, { knownFrom: "asc" }],
      }),
    ),
    ifMigrated(prisma.series.findMany({ where: { headline: true }, orderBy: { id: "asc" } })),
  ]);
  if (!rows || !series) return [];

  return series.flatMap((item) => {
    const periods = new Map<string, RevisedPeriod>();
    for (const row of rows) {
      if (row.seriesId !== item.id) continue;
      const key = row.periodStart.toISOString().slice(0, 10);
      const label = formatDate(row.periodStart, PERIOD_PATTERNS[item.frequency]);
      const period = periods.get(key) ?? { key, label, versions: [] };
      const text = formatValue(row.value, item.unit);
      // Skip versions that differ only in digits the site never shows.
      if (period.versions.at(-1)?.text !== text) {
        period.versions.push({
          knownFrom: row.knownFrom.toISOString(),
          estimated: row.knownFromEstimated,
          value: row.value,
          text,
        });
      }
      periods.set(key, period);
    }

    const revised = [...periods.values()].filter((period) => period.versions.length > 1);
    if (revised.length === 0) return [];
    const mostRevised = revised.reduce((a, b) => (spread(b) > spread(a) ? b : a)).key;
    return [{ id: item.id, name: item.name, unit: item.unit, periods: revised, mostRevised }];
  });
}
