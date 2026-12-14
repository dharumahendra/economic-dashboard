import axios from "axios";
import { describeError } from "@/lib/errors";

const WORLDBANK_BASE_URL =
  process.env.WORLDBANK_BASE_URL || "https://api.worldbank.org/v2/country/ID";

const AXIOS_CONFIG = {
  headers: {
    "User-Agent":
      "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
    Accept: "application/json",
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

// The first element is World Bank paging metadata, which is not used.
type WorldBankResponse = [unknown, WorldBankItem[]];

export async function fetchInflationFromWB() {
  const INDICATOR = "FP.CPI.TOTL.ZG";

  try {
    const url = `${WORLDBANK_BASE_URL}/indicator/${INDICATOR}?format=json&per_page=35`;
    const response = await axios.get<WorldBankResponse>(url, AXIOS_CONFIG);

    if (response.data && Array.isArray(response.data && response.data[1])) {
      const data = response.data[1];

      const formattedDataInflation = data
        .filter((item) => item.value !== null)
        .map((item) => {
          return {
            date: new Date(`${item.date}-01-01`),
            value: item.value,
            category: "Inflation",
            source: "World Bank API",
          };
        });

      const has2025 = formattedDataInflation.some(
        (item) => item.date.getFullYear() === 2025,
      );

      if (!has2025) {
        console.warn("[worldbank-api] no 2025 inflation yet; using manual BI value");

        formattedDataInflation.unshift({
          date: new Date("2025-01-01"),
          value: 2.37,
          category: "Inflation",
          source: "BI (Temporary Manual)",
        });
      }

      return formattedDataInflation;
    }

    return [];
  } catch (error) {
    console.error("[worldbank-api] inflation request failed:", describeError(error));
    return [];
  }
}

export async function fetchGDPFromWB() {
  const IND_NOMINAL = "NY.GDP.MKTP.CD";
  const IND_GROWTH = "NY.GDP.MKTP.KD.ZG";

  try {
    const URL_NOMINAL = `${WORLDBANK_BASE_URL}/indicator/${IND_NOMINAL}?format=json&per_page=35`;
    const URL_GROWTH = `${WORLDBANK_BASE_URL}/indicator/${IND_GROWTH}?format=json&per_page=35`;
    
    const [resNominal, resGrowth] = await Promise.all([
      axios.get<WorldBankResponse>(`${URL_NOMINAL}`, AXIOS_CONFIG),
      axios.get<WorldBankResponse>(`${URL_GROWTH}`, AXIOS_CONFIG),
    ]);

    const dataNominal =
      resNominal.data && resNominal.data[1] ? resNominal.data[1] : [];
    const dataGrowth =
      resGrowth.data && resGrowth.data[1] ? resGrowth.data[1] : [];

    const growthMap: Record<string, number> = {};
    
    dataGrowth.forEach((item) => {
      if (item.value !== null) {
        growthMap[item.date] = item.value;
      }
    });

    const formattedDataGDP = dataNominal
      .filter((item) => item.value !== null)
      .map((item) => {
        const growthValue = growthMap[item.date] ?? 0;

        return {
          date: new Date(`${item.date}-01-01`),
          value: item.value,
          growth: growthValue,
          source: "World Bank API",
        };
      });

    const has2025 = formattedDataGDP.some(
      (item) => item.date.getFullYear() === 2025,
    );

    if (!has2025) {
      console.warn("[worldbank-api] no 2025 GDP yet; using manual IMF/BPS values");

      formattedDataGDP.unshift({
        date: new Date("2025-01-01"),
        value: 1440000000000,
        growth: 5.01,
        source: "IMF & BPS",
      });
    }

    // formattedDataGDP.sort((a, b) => a.date.getTime() - b.date.getTime());

    return formattedDataGDP;
  } catch (error) {
    console.error("[worldbank-api] GDP request failed:", describeError(error));
    return [];
  }
}
