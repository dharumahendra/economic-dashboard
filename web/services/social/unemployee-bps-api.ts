import axios from "axios";
import { describeError } from "@/lib/errors";

const BPS_BASE_URL =
  process.env.BPS_BASE_URL ||
  "https://webapi.bps.go.id/v1/api/list/model/data/lang/ind";
const BPS_API_KEY = process.env.BPS_API_KEY;

if (!BPS_API_KEY) {
  console.warn("⚠️ BPS_API_KEY is not set! Fetching will fail.");
}

export interface UnemployementRecord {
  category: string;
  percentage: number;
  year: number;
  source: string;
}

interface BPSResponse {
  status: string;
  "data-availability": string;
  vervar: { val: number; label: string }[];
  tahun: { val: number; label: string }[];
  var: Array<{ val: number; label: string }>;
  turvar: Array<{ val: number; label: string }>;
  turtahun: Array<{ val: number }>;
  datacontent: Record<string, number>;
}

export interface UnemployementData {
  category: string;
  percentage: number;
  year: number;
  source: string;
}

export async function fetchUnemployementFromBPS(): Promise<
  UnemployementRecord[]
> {
  const DOMAIN = "0000";
  const ID_VAR = "1179";
  const CURRENT_YEAR = new Date().getFullYear() - 1900;

  const allResults: UnemployementRecord[] = [];

  for (let year = 115; year <= CURRENT_YEAR; year++) {
    try {
      // The key is part of the path, so this URL must never be logged.
      const url = `${BPS_BASE_URL}/domain/${DOMAIN}/var/${ID_VAR}/th/${year.toString()}/key/${BPS_API_KEY}`;

      const response = await axios.get<BPSResponse>(url);
      const data = response.data;

      if (
        data &&
        data.status === "OK" &&
        data["data-availability"] === "available" &&
        data.datacontent
      ) {
        const dataYear = year + 1900;

        const varID = data.var[0].val;
        const turvar = data.turvar[0].val;
        const tahun = data.tahun[0].val;
        const turtahun = data.turtahun[0].val;

        const yearlyData = data.vervar.map((item) => {
          const key = `${item.val}${varID}${turvar}${tahun}${turtahun}`;

          const percentValue = data.datacontent[key] ?? 0;

          return {
            category: item.label,
            percentage: percentValue,
            year: dataYear,
            source: "BPS API Indonesia",
          };
        });
        allResults.push(...yearlyData);
      }
    } catch (error) {
      console.warn(`[bps] no data for ${year + 1900}:`, describeError(error));
    }
  }

  console.info(`[bps] collected ${allResults.length} unemployment records`);
  return allResults;
}
