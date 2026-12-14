import axios from "axios";

const API_KEY = process.env.EXCHANGERATE_API_KEY;
const url = `https://v6.exchangerate-api.com/v6/${API_KEY}/latest/USD`;

export async function fetchExchangeRate() {
  console.log("🔍 Fetching Exchange Rate...");

  try {
    const response = await axios.get(url);

    console.log("📩 API Response: ", JSON.stringify(response.data, null, 2));

    if (response.data && response.data.result === "success") {
      const rateIDR = response.data.conversion_rates?.IDR;

      if (!rateIDR) {
        console.warn("⚠️ Rate IDR tidak ditemukan dalam convertion_rates");
        return [];
      }

      console.log(`✅ Rate USD to IDR: Rp ${rateIDR}`);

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
      console.error("API Error Type: ", response.data["error-type"]);
      return [];
    }
  } catch (error: any) {
    console.error("Network/Axios Error:", error.message);
    return [];
  }
}
