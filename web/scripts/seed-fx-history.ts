import axios from "axios";
import { prisma } from "@/lib/prisma";
import { describeError } from "@/lib/errors";

// Backfills USD/IDR history from Frankfurter (2005 to now). Idempotent: rows are upserted.
// Run with `pnpm db:seed`, only on a new database: the pipeline's backfill reads this history.

const START_YEARS = 2005;
const END_YEARS = new Date().getFullYear();

async function seedHistoryBulk() {
  console.log("Start historical seeding...");

  for (let year = START_YEARS; year <= END_YEARS; year++) {
    const startDate = `${year}-01-01`;
    const endDate = `${year}-12-31`;

    console.log(`Fetching data for year: ${year}`);

    try {
    const url = `https://api.frankfurter.app/${startDate}..${endDate}?from=USD&to=IDR`;
    const response = await axios.get(url);

      if (response.data && response.data.rates) {
        const rates = response.data.rates;
        const dates = Object.keys(rates);

        console.log(`Found ${dates.length} trading days. Saving to DB...`);

        await Promise.all(
          dates.map(async (dateString) => {
            const rateIDR = rates[dateString].IDR;
            const spread = 0.015;
            const buyRate = Math.floor(rateIDR * (1 - spread));
            const sellRate = Math.floor(rateIDR * (1 + spread));

            await prisma.exchangeRate.upsert({
              where: {
                date_currency: {
                  date: new Date(dateString),
                  currency: "USD",
                },
              },
              update: {
                buyRate: buyRate,
                sellRate: sellRate,
                rate: rateIDR,
              },
              create: {
                date: new Date(dateString),
                currency: "USD",
                buyRate: buyRate,
                sellRate: sellRate,
                rate: rateIDR,
                source: "Frankfurter (Bulk History)",
              },
            });
          }),
        );

        console.log(` Year ${year} completed!`);
      } else {
        console.warn(` Console not found for year ${year}!`);
      }
    } catch (error) {
      console.error(` Failed fetching year ${year}:`, describeError(error));
    }

    await new Promise((r) => setTimeout(r, 500));
  }

  console.log("ALL DONE! History seeding finished.");
}

seedHistoryBulk()
  .then(() => prisma.$disconnect())
  .catch(async (e) => {
    console.error(e);
    await prisma.$disconnect();
    process.exit(1);
  });
