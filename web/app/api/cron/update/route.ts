// Untuk trigger update data ke DB otomatis
import { NextRequest, NextResponse } from "next/server";
import {
  fetchInflationFromWB,
  fetchGDPFromWB,
} from "@/services/economic/worldbank-api";
import { fetchExchangeRate } from "@/services/economic/exchangerate-api";
import { prisma } from "@/lib/prisma";
import { formatWIB } from "@/lib/date-utils";

export const dynamic = "force-dynamic";
export const maxDuration = 60;

async function updateAllData() {
  console.log("🔄 Starting update process...");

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

  return {
    success: true,
    message: "Data updated successfully",
    stats: { inflation: inflationCount, gdp: gdpCount, kurs: kursCount },
    timestamp: formatWIB(new Date()),
    timezone: "Asia/Jakarta",
  };
}

export async function POST(request: NextRequest) {
  try {
    const authHeader = request.headers.get("authorization");

    if (authHeader !== `Bearer ${process.env.ADMIN_SECRET}`) {
      return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
    }

    const result = await updateAllData();
    return NextResponse.json(result);
  } catch (error: any) {
    console.error("Error (POST):", error);
    return NextResponse.json(
      { error: error.message || "Failed to update" },
      { status: 500 },
    );
  }
}

export async function GET(request: NextRequest) {
  try {
    const authHeader = request.headers.get("authorization");

    if (authHeader !== `Bearer ${process.env.CRON_SECRET}`) {
      return NextResponse.json({ error: "Unauthorization" }, { status: 401 });
    }

    const result = await updateAllData();
    return NextResponse.json(result);
  } catch (error: any) {
    console.error("Error (Cron/GET)", error);
    return NextResponse.json(
      { error: error.message || "Failed to update" },
      { status: 500 },
    );
  }
}
