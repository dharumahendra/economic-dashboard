// Prints the 3 newest rows of each table. Run with `pnpm tsx scripts/check-db.ts`.
import { prisma } from "@/lib/prisma";

async function main() {
  console.log("Memeriksa database...\n");

  const inflation = await prisma.inflationData.findMany({
    take: 3,
    orderBy: { date: "desc" },
  });

  console.log("DATA INFLASI TERBARU (TOP 3)");
  console.table(
    inflation.map((i) => ({
      Date: i.date.toISOString().split("T")[0],
      Category: i.category,
      Value: i.value + "%",
    })),
  );

  const gdp = await prisma.gDPData.findMany({
    take: 3,
    orderBy: { date: "desc" },
  });

  console.log("DATA GDP TERBARU (TOP 3)");
  console.table(
    gdp.map((g) => ({
      Date: g.date.toISOString().split("T")[0],
      Growth: g.growth ? g.growth + "%" : "-",
      Value: g.value,
    })),
  );

  const kurs = await prisma.exchangeRate.findMany({
    take: 3,
    orderBy: { date: "desc" },
  });

  console.log("DATA KURS TERBARU (TOP 3)");
  console.table(
    kurs.map((k) => ({
      Date: k.date.toISOString().split("T")[0],
      Currency: k.currency,
      Buy: k.buyRate,
      Sell: k.sellRate,
    })),
  );
}

main()
  .catch((e) => {
    console.error(e);
    process.exitCode = 1;
  })
  .finally(() => prisma.$disconnect());
