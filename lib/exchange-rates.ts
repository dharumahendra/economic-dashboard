import { unstable_cache } from "next/cache";
import { prisma } from "@/lib/prisma";

export type RateRow = {
  date: string;
  rate: number;
  buyRate: number;
  sellRate: number;
};

/**
 * USD/IDR history, thinned out so the page does not pull every daily quote
 * (thousands of rows) from the database on each request:
 * - the last 13 months stay daily, for the 1 month to 1 year ranges;
 * - the 13 to 61 months before the newest quote keep one quote per week;
 * - every month keeps its last quote, which the month-end table relies on.
 * The window is anchored on the newest quote, as `withinRange` is.
 */
async function loadRates() {
  const [rows, sources] = await Promise.all([
    prisma.$queryRaw<{ date: Date; rate: number; buyRate: number; sellRate: number }[]>`
      WITH usd AS (
        SELECT date, rate, "buyRate", "sellRate"
        FROM "ExchangeRate"
        WHERE currency = 'USD'
      ),
      latest AS (SELECT max(date) AS newest FROM usd),
      daily AS (
        SELECT usd.* FROM usd, latest
        WHERE usd.date >= latest.newest - interval '13 months'
      ),
      weekly AS (
        SELECT DISTINCT ON (date_trunc('week', usd.date)) usd.*
        FROM usd, latest
        WHERE usd.date >= latest.newest - interval '61 months'
        ORDER BY date_trunc('week', usd.date), usd.date DESC
      ),
      monthly AS (
        SELECT DISTINCT ON (date_trunc('month', date)) *
        FROM usd
        ORDER BY date_trunc('month', date), date DESC
      )
      SELECT * FROM daily
      UNION
      SELECT * FROM weekly
      UNION
      SELECT * FROM monthly
      ORDER BY date ASC
    `,
    // Prisma's `distinct` dedupes in memory after fetching every row; do it in SQL.
    prisma.$queryRaw<{ source: string | null }[]>`
      SELECT DISTINCT source FROM "ExchangeRate" WHERE currency = 'USD'
    `,
  ]);

  return {
    rates: rows.map((row) => ({
      date: row.date.toISOString(),
      rate: row.rate,
      buyRate: row.buyRate,
      sellRate: row.sellRate,
    })) satisfies RateRow[],
    sources: sources.map((item) => item.source),
  };
}

export const getExchangeRates = unstable_cache(loadRates, ["usd-exchange-rates"], {
  revalidate: 3600,
});
