import axios from "axios";
import { headers } from "next/headers";

const WORLDBANK_BASE_URL =
  process.env.WORLDBANK_BASE_URL || "https://api.worldbank.org/v2/country/ID";

const AXIOS_CONFIG = {
  headers: {
    "User-Agent":
      '"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"',
    Accept: "aplication/json",
  },
};

interface WorldBankItem {
  indicator: { id: string; value: string };
  country: { id: string; value: string };
  date: string;
  value: number | null;
  category: string;
  source: string;
}

type WorldBankResponse = [any, WorldBankItem[]];

export async function fetchInflationFromWB() {
  console.log("Fetching Inflation Data from World Bank...");
  const IND_INFLATION = "FP.CPI.TOTL.ZG";
  const IND_GDP = "FP.CPI.TOTL.ZG";
  const IND_GROWTH = "FP.CPI.TOTL.ZG";

  try {
    const urlInflation = `${WORLDBANK_BASE_URL}/indicator/${IND_INFLATION}?format=json&per_page=35`;
    const urlGDP = `${WORLDBANK_BASE_URL}/indicator/${IND_GDP}?format=json&per_page=35`;
    const urlGrowth = `${WORLDBANK_BASE_URL}/indicator/${IND_GROWTH}?format=json&per_page=35`;

    const [resInflation, resGDP, resGrowth] = await Promise.all([
      axios.get<WorldBankResponse>(urlInflation, AXIOS_CONFIG),
      axios.get<WorldBankResponse>(urlGDP, AXIOS_CONFIG),
      axios.get<WorldBankResponse>(urlGrowth, AXIOS_CONFIG),
    ]);

    const dataInflation =
      resInflation.data && resInflation.data[1] ? resInflation.data[1] : [];
    const dataGDP = resGDP.data && resGDP.data[1] ? resGDP.data[1] : [];
    const dataGrowth = resGrowth && resGrowth.data[1] ? resGrowth.data[1] : [];

    const GDPMap: Record<string, number> = {};
    const growthMap: Record<string, number> = {};

    dataGDP.forEach((item) => {
      if (item.value !== null) {
        GDPMap[item.date] = item.value;
      }
    });

    dataGrowth.forEach((item) => {
      if (item.value !== null) {
        growthMap[item.date] = item.value;
      }
    });

    const formattedData = dataInflation
      .filter((item) => item.value !== null)
      .map((item) => {
        const GDPValue = GDPMap[item.date] ?? 0;
        const growthValue = growthMap[item.date] ?? 0;

        return {
          date: new Date(`${item.date}-01-01`),
          value: item.value,
          gdp: GDPValue,
          growth: growthValue,
          source: "World Bank API",
        };
      });

    const has2025 = formattedData.some(
      (item) => item.date.getFullYear() === 2025,
    );

    if (!has2025) {
      formattedData.unshift({
        date: new Date("2025-01-01"),
        value: 2.37,
        gdp: 1440000000000,
        growth: 5.01,
        source: "IMF, BPS, and BI (Temporary)",
      });
    }

    return formattedData;
    // }
  } catch (error) {}
}
