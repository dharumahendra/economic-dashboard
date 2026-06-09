"use client";

import { useState, useMemo } from "react";
import { ExchangeChart } from "./ExchangeChart";

interface DashboardProps {
  data: Array<{
    date: string | Date;
    buyRate: number;
    sellRate: number;
    rate: number;
  }>;
}

type TimeRange = "1M" | "3M" | "6M" | "1Y" | "5Y" | "all";

export function ExchangeDashboard({ data }: DashboardProps) {
  const [range, setRange] = useState<TimeRange>("1Y");

  const filteredData = useMemo(() => {
    let result = data;

    if (range !== "all") {
      const now = new Date();
      const cutOfDate = new Date();

      switch (range) {
        case "1M":
          cutOfDate.setMonth(now.getMonth() - 1);
          break;
        case "3M":
          cutOfDate.setMonth(now.getMonth() - 3);
          break;
        case "6M":
          cutOfDate.setMonth(now.getMonth() - 6);
          break;
        case "1Y":
          cutOfDate.setFullYear(now.getFullYear() - 1);
          break;
        case "5Y":
          cutOfDate.setFullYear(now.getFullYear() - 5);
          break;
      }

      result = data.filter((item) => {
        const itemDate = new Date(item.date);
        return itemDate >= cutOfDate;
      });
    }

    return result.sort(
      (a, b) => new Date(a.date).getTime() - new Date(b.date).getTime(),
    );
  }, [range, data]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row justify-between items-center gap-4">
        {/* FITUR TERTINGGI DAN TERENDAH DALAM DURASI */}
        <div className="flex gap-4"></div>

        {/* Filter Buttons */}
        <div className="bg-gray-100 p-1 rounded-lg flex space-x-1 overflow-x-auto">
          {(["1M", "3M", "6M", "1Y", "5Y", "all"] as const).map((r) => (
            <button
              key={r}
              onClick={() => setRange(r)}
              className={`px-3 py-1.5 text-xs font-medium rounded-md transition-all 
                whitespace-nowrap ${
                  range === r
                    ? "bg-white text-orange-600 shadow-sm ring-1 ring-black"
                    : "text-gray-500 hover:text-gray-900 hover:bg-gray-200/50"
                }`}
            >
              {r === "all" ? "Max" : r}
            </button>
          ))}
        </div>
      </div>

      <ExchangeChart data={filteredData} />

      <div>Sumber data: Frankfurter API (ECB) & ExchangeRate API</div>
    </div>
  );
}
