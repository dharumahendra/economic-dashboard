import axios from "axios";
import { describeError } from "@/lib/errors";

const API_KEY = process.env.EXCHANGERATE_API_KEY;
// The key is part of the path, so this URL must never be logged.
const url = `https://v6.exchangerate-api.com/v6/${API_KEY}/latest/USD`;

export async function fetchExchangeRate() {
  try {
    const response = await axios.get(url);

    if (response.data && response.data.result === "success") {
      const rateIDR = response.data.conversion_rates?.IDR;

      if (!rateIDR) {
        console.warn("[exchangerate-api] IDR missing from conversion_rates");
        return [];
      }

      const spread = 0.015;
      const buyRate = Math.floor(rateIDR * (1 - spread));
      const sellRate = Math.floor(rateIDR * (1 + spread));

      return [
        {
          date: new Date(),
          currency: "USD",
          rateIDR: rateIDR,
          buy: buyRate,
          sell: sellRate,
        },
      ];
    } else {
      console.error("[exchangerate-api] API error:", response.data?.["error-type"]);
      return [];
    }
  } catch (error) {
    console.error("[exchangerate-api] request failed:", describeError(error));
    return [];
  }
}
