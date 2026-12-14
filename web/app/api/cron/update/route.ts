// Untuk trigger update data ke DB otomatis
import { NextRequest, NextResponse } from "next/server";
import {
  fetchInflationFromWB,
  fetchGDPFromWB,
} from "@/services/economic/worldbank-api";
import { fetchExchangeRate } from "@/services/economic/exchangerate-api";
import { prisma } from "@/lib/prisma";
import { formatWIB } from "@/lib/date-utils";
import { describeError } from "@/lib/errors";

export const dynamic = "force-dynamic";
export const maxDuration = 60;

// An unset secret must never authorize: `Bearer ${undefined}` would match the header "Bearer undefined".
function isAuthorized(request: NextRequest, secret: string | undefined) {
  return Boolean(secret) && request.headers.get("authorization") === `Bearer ${secret}`;
}

async function updateAllData() {
  const [inflationData, gdpData, exchangeData] = await Promise.all([
    fetchInflationFromWB(),
    fetchGDPFromWB(),
    fetchExchangeRate(),
  ]);

  let inflationCount = 0;
  if (Array.isArray(inflationData)) {
    for (const item of inflationData) {
      await prisma.inflationData.upsert({
        where: {
          date_category: {
            date: item.date,
            category: item.category || "Inflation",
          },
        },
        update: { value: item.value ?? 0 },
        create: {
          date: item.date,
          value: item.value ?? 0,
          category: item.category || "Inflation",
          source: item.source,
        },
      });
      inflationCount++;
    }
  }

  let gdpCount = 0;
  if (Array.isArray(gdpData)) {
    for (const item of gdpData) {
      await prisma.gDPData.upsert({
        where: { date: item.date },
        update: { value: item.value ?? 0, growth: item.growth ?? 0 },
        create: {
          date: item.date,
          value: item.value ?? 0,
          growth: item.growth ?? 0,
          source: item.source,
        },
      });
      gdpCount++;
    }
  }

  let kursCount = 0;
  if (Array.isArray(exchangeData)) {
    for (const item of exchangeData) {
      await prisma.exchangeRate.upsert({
        where: {
          date_currency: {
            date: item.date,
            currency: item.currency,
          },
        },
        update: { buyRate: item.buy, sellRate: item.sell, rate: item.rateIDR },
        create: {
          date: item.date,
          currency: item.currency,
          buyRate: item.buy,
          sellRate: item.sell,
          rate: item.rateIDR,
          source: "Exchangerate API",
        },
      });
      kursCount++;
    }
  }

  const stats = { inflation: inflationCount, gdp: gdpCount, kurs: kursCount };
  console.info("[cron/update] done", stats);

  return {
    success: true,
    message: "Data updated successfully",
    stats,
    timestamp: formatWIB(new Date()),
    timezone: "Asia/Jakarta",
  };
}

async function handle(request: NextRequest, secret: string | undefined, label: string) {
  if (!isAuthorized(request, secret)) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  try {
    return NextResponse.json(await updateAllData());
  } catch (error) {
    console.error(`[cron/update] ${label} failed:`, describeError(error));
    return NextResponse.json({ error: "Failed to update" }, { status: 500 });
  }
}

export async function POST(request: NextRequest) {
  return handle(request, process.env.ADMIN_SECRET, "POST");
}

export async function GET(request: NextRequest) {
  return handle(request, process.env.CRON_SECRET, "GET");
}
