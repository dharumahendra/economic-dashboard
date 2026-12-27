import { ifMigrated } from "@/lib/if-migrated";
import { prisma } from "@/lib/prisma";

const MONTH_ON_MONTH = "bps.cpi.mtm.0000";
const YEAR_ON_YEAR = "bps.cpi.yoy.0000";

/** `mtm` compares with the month before, `yoy` with the same month a year earlier (from 2024). */
export type MonthlyInflationPoint = {
  date: string;
  mtm: number | null;
  yoy: number | null;
};

export async function getMonthlyInflation(): Promise<MonthlyInflationPoint[]> {
  const rows = await ifMigrated(
    prisma.observation.findMany({
      where: { seriesId: { in: [MONTH_ON_MONTH, YEAR_ON_YEAR] } },
      orderBy: { periodStart: "asc" },
      select: { seriesId: true, periodStart: true, value: true },
    }),
  );

  const months = new Map<string, MonthlyInflationPoint>();
  for (const { seriesId, periodStart, value } of rows ?? []) {
    const date = periodStart.toISOString();
    const point = months.get(date) ?? { date, mtm: null, yoy: null };
    if (seriesId === MONTH_ON_MONTH) point.mtm = value;
    else point.yoy = value;
    months.set(date, point);
  }
  return [...months.values()];
}
