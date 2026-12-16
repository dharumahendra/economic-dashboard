// Untuk data terbaru dari API -> Disimpan di DB
import { prisma } from "@/lib/prisma";
import { describeError } from "@/lib/errors";
import {
  fetchGDPFromWB,
  fetchInflationFromWB,
} from "@/services/economic/worldbank-api";
import { fetchExchangeRate } from "@/services/economic/exchangerate-api";
import {
  fetchUnemployementFromBPS,
  UnemployementRecord,
} from "@/services/social/unemployee-bps-api";

async function updateInflationData() {
  try {
    const inflationData = await fetchInflationFromWB();

    for (const item of inflationData) {
      await prisma.inflationData.upsert({
        where: {
          date_category: {
            date: item.date,
            category: item.category,
          },
        },

        update: {
          value: item.value ?? 0,
        },

        create: {
          date: item.date,
          value: item.value ?? 0,
          category: item.category,
          source: item.source,
        },
      });
    }

    console.log(
      `Succesfully updated ${inflationData.length} inflation records`,
    );
  } catch (error) {
    console.error("Error updating inflation data:", error);
    throw error;
  }
}

async function updateGDPData() {
  try {
    const gdpData = await fetchGDPFromWB();

    for (const item of gdpData) {
      await prisma.gDPData.upsert({
        where: {
          date: item.date,
        },
        update: {
          value: item.value ?? 0,
          growth: item.growth ?? 0,
        },
        create: {
          date: item.date,
          value: item.value ?? 0,
          growth: item.growth ?? 0,
          source: item.source,
        },
      });
    }

    console.log(`Successfully update ${gdpData.length} GDP records`);
  } catch (error) {
    console.error("Error updating GDP data:", error);
    throw error;
  }
}

async function updateExchangeRates() {
  console.log("Fetching Exchange Rates...");
  const data = await fetchExchangeRate();

  for (const item of data) {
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
        source: "Exchange Rate API",
      },
    });
  }
  console.log(`Exchange Rates updated: ${data.length} records`);
}

async function updateUnemploymentData() {
  try {
    const unemploymentData: UnemployementRecord[] =
      await fetchUnemployementFromBPS();

    if (!unemploymentData || unemploymentData.length === 0) {
      console.log("⚠️ No unemployement data found to update.");
      return;
    }

    for (const item of unemploymentData) {
      await prisma.unemploymentData.upsert({
        where: {
          year_category: {
            year: item.year,
            category: item.category,
          },
        },
        update: {
          percentage: item.percentage,
        },
        create: {
          year: item.year,
          category: item.category,
          percentage: item.percentage,
          source: item.source,
        },
      });
    }
    console.log("✅ Unemployement Data updated successfully!");
  } catch (error) {
    console.error("❌ Error updating unemployment data:", describeError(error));
    throw error;
  }
}

async function main() {
  try {
    console.log("Starting Data update...");

    await updateInflationData();
    await updateGDPData();
    await updateExchangeRates();
    await updateUnemploymentData();

    console.log("All data updated successfully!");
  } catch (e) {
    console.error(e);
    process.exit(1);
  } finally {
    await prisma.$disconnect();
  }
}

main()
  .then(() => prisma.$disconnect())
  .catch(async (e) => {
    console.error("Fatal error:", e);
    await prisma.$disconnect();
    process.exit(1);
  });
