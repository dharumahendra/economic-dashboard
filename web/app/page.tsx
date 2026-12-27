import { prisma } from "@/lib/prisma";
import HomePage from "@/app/Home";
import { formatDate } from "@/lib/format";

// Without this the page would keep the figures of the last deploy.
export const revalidate = 3600;

const yearOf =(date: Date) => Number(formatDate(date, "yyyy"));

function yearSpan(from: Date | number | null, to: Date | number | null) {
  if (from === null || to === null) return null;
  const year = (value: Date | number) =>
    typeof value === "number" ? value : yearOf(value);
  return `${year(from)}–${year(to)}`;
}

export default async function Home() {
  const [inflation, gdp, rate, inflationSpan, gdpSpan, rateSpan, unemploymentSpan] =
    await Promise.all([
      prisma.inflationData.findFirst({ orderBy: { date: "desc" } }),
      prisma.gDPData.findFirst({
        where: { growth: { not: null } },
        orderBy: { date: "desc" },
      }),
      prisma.exchangeRate.findFirst({
        where: { currency: "USD" },
        orderBy: { date: "desc" },
      }),
      prisma.inflationData.aggregate({ _min: { date: true }, _max: { date: true } }),
      prisma.gDPData.aggregate({ _min: { date: true }, _max: { date: true } }),
      prisma.exchangeRate.aggregate({
        where: { currency: "USD" },
        _min: { date: true },
        _max: { date: true },
      }),
      prisma.unemploymentData.aggregate({ _min: { year: true }, _max: { year: true } }),
    ]);

  const latestUnemploymentYear = unemploymentSpan._max.year;
  const unemployment =
    latestUnemploymentYear === null
      ? null
      : await prisma.unemploymentData.findFirst({
          where: { year: latestUnemploymentYear },
          orderBy: { percentage: "desc" },
        });

  return (
    <HomePage
      figures={{
        rate: rate && { value: rate.rate, date: rate.date.toISOString() },
        inflation: inflation && { value: inflation.value, year: yearOf(inflation.date) },
        growth:
          gdp && gdp.growth !== null
            ? { value: gdp.growth, year: yearOf(gdp.date) }
            : null,
        unemployment: unemployment && {
          value: unemployment.percentage,
          category: unemployment.category,
        },
        spans: {
          inflation: yearSpan(inflationSpan._min.date, inflationSpan._max.date),
          gdp: yearSpan(gdpSpan._min.date, gdpSpan._max.date),
          rate: yearSpan(rateSpan._min.date, rateSpan._max.date),
          unemployment: yearSpan(unemploymentSpan._min.year, unemploymentSpan._max.year),
        },
      }}
    />
  );
}
