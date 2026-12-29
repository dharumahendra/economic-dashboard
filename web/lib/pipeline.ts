import { ifMigrated } from "@/lib/if-migrated";
import { prisma } from "@/lib/prisma";

const HOUR_MS = 60 * 60 * 1000;
const DAY_MS = 24 * HOUR_MS;
const RUNS_SHOWN = 30;
const RUN_OVERDUE_MS = 36 * HOUR_MS; // NFR-15: daily data is at most 36 hours old

// Days a series may lag. Mirrors FRESHNESS in pipeline/src/i360_pipeline/contracts/quality.py.
const MAX_AGE_DAYS: Record<string, number> = {
  daily: 4,
  workday: 7,
  monthly: 45,
  event: 50,
  annual: 732,
};

/** What the pipeline fetches: the series ids it covers and the name of its ingest step. */
const DATASETS = [
  { step: "bps_cpi", prefix: "bps.cpi.", name: "Inflasi bulanan", source: "BPS" },
  { step: "pihps", prefix: "pihps.", name: "Harga pangan", source: "PIHPS Bank Indonesia" },
  { step: "bi_rate", prefix: "bi.policy_rate", name: "BI-Rate", source: "Bank Indonesia" },
  { step: "bi_jisdor", prefix: "fx.jisdor", name: "Kurs JISDOR", source: "Bank Indonesia" },
  {
    step: "fx",
    prefix: "fx.usd_idr",
    name: "Kurs dolar AS",
    source: "Frankfurter, ExchangeRate-API",
  },
  { step: "worldbank", prefix: "wb.", name: "PDB dan inflasi tahunan", source: "World Bank" },
  { step: "bps", prefix: "bps.unemployment.", name: "Pengangguran", source: "BPS" },
] as const;

export type Health = "ok" | "warning" | "error";

export type DatasetStatus = {
  name: string;
  source: string;
  newestPeriod: Date;
  lastChange: Date;
  health: Health;
  label: string;
};

export function datasetName(step: string) {
  return DATASETS.find((dataset) => dataset.step === step)?.name ?? step;
}

/** Null when the pipeline has not written its tables yet. */
export async function getPipelineStatus() {
  const [runs, series] = await Promise.all([
    ifMigrated(
      prisma.pipelineRun.findMany({ orderBy: { startedAt: "desc" }, take: RUNS_SHOWN }),
    ),
    ifMigrated(prisma.series.findMany({ where: { headline: true } })),
  ]);
  if (!runs?.length || !series) return null;

  const latest = runs[0];
  const [checks, [{ bytes }]] = await Promise.all([
    prisma.dataQualityCheck.findMany({
      where: { runId: latest.id },
      orderBy: { position: "asc" },
    }),
    prisma.$queryRaw<[{ bytes: number }]>`
      SELECT pg_database_size(current_database())::float8 AS bytes
    `,
  ]);

  const now = Date.now();
  const failedSteps = new Set(
    checks.filter((c) => c.check === "source" && c.level === "error").map((c) => c.source),
  );

  const datasets = DATASETS.flatMap((dataset): DatasetStatus[] => {
    const members = series.filter((item) => item.id.startsWith(dataset.prefix));
    if (members.length === 0) return [];

    // A dataset is as fresh as its oldest series.
    const oldest = members.reduce((a, b) => (b.newestPeriod < a.newestPeriod ? b : a));
    const newestChange = members.reduce((a, b) => (b.lastChange > a.lastChange ? b : a));
    // One extra day because the period ends at the end of `newestPeriod`, not at its start.
    const late = members.some(
      (item) =>
        now - item.newestPeriod.getTime() > ((MAX_AGE_DAYS[item.frequency] ?? 0) + 1) * DAY_MS,
    );
    const [health, label]: [Health, string] = failedSteps.has(dataset.step)
      ? ["error", "Gagal diambil"]
      : late
        ? ["warning", "Terlambat"]
        : ["ok", "Terbaru"];
    return [
      {
        name: dataset.name,
        source: dataset.source,
        newestPeriod: oldest.newestPeriod,
        lastChange: newestChange.lastChange,
        health,
        label,
      },
    ];
  });

  return {
    latest,
    runs,
    datasets,
    findings: checks.filter((check) => check.check !== "source"),
    overdue: now - latest.startedAt.getTime() > RUN_OVERDUE_MS,
    databaseBytes: bytes,
  };
}
