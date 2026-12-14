import axios from "axios";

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

type WorldBankResponse = [any, WorldBankItem[]];

export async function fetchInflationFromWB() {
  const INDICATOR = "FP.CPI.TOTL.ZG";
  console.log("🔍 Fetching Inflation from World Bank...");

  try {
    const url = `${WORLDBANK_BASE_URL}/indicator/${INDICATOR}?format=json&per_page=35`;
    const response = await axios.get<WorldBankResponse>(url, AXIOS_CONFIG);

    if (response.data && Array.isArray(response.data && response.data[1])) {
      const data = response.data[1];
      console.log(`✅ Get ${data.length} Inflation Data from WB.`);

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
        console.log(
          `Can't found Inflation Data 2025 World Bank. Use manual data from Bank Indonesia...`,
        );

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
    console.error(`❌ Error fetching Inflation data from World Bank`);
    return [];
  }
}

export async function fetchGDPFromWB() {
  const IND_NOMINAL = "NY.GDP.MKTP.CD";
  const IND_GROWTH = "NY.GDP.MKTP.KD.ZG";
  console.log("🔍 Fetching GDP & Growth from World Bank");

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

    console.log(
      `✅ Success! Nominal: ${dataNominal.length} data, Growth: ${dataGrowth.length} data.`,
    );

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
      console.log(
        `Can't found GDP & Growth 2025 from World Bank. Use manual data from BPS...`,
      );

      formattedDataGDP.unshift({
        date: new Date("2025-01-01"),
        value: 1440000000000,
        growth: 5.01,
        source: "IMF & BPS",
      });
    }

    // formattedDataGDP.sort((a, b) => a.date.getTime() - b.date.getTime());

    return formattedDataGDP;
  } catch (error: any) {
    console.error("❌ Error fetching GDP data from World Bank", error.message);
    if (error.response) console.error("Status: ", error.response.status);
    return [];
  }
}
