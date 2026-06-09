"use client";

import { useState, useMemo } from "react";
import { GDPChart } from "./GDPChart";

interface GDPDashboardProps {
  data: Array<{
    date: string;
    value: number;
    growth: number | null;
  }>;
}

type TimeRange = "5y" | "10y" | "15y" | "20y" | "25y" | "all";

export function GDPDashboard({ data }: GDPDashboardProps) {
  const [range, setRange] = useState<TimeRange>("10y");

  const filteredData = useMemo(() => {
    if (range === "all") return data;

    const currentYear = new Date().getFullYear();
    const yearsToSubtract = parseInt(range.replace("y", ""));
    const cutoffYear = currentYear - yearsToSubtract;

    return data.filter((item) => {
      const itemYear = new Date(item.date).getFullYear();
      return itemYear >= cutoffYear;
    });
  }, [range, data]);

  return (
    <div className="space-y-6">
      <div className="flex justify-end">
        <div className="bg-gray-100 p-1 rounded-lg flex space-x-1">
          {(["5y", "10y", "15y", "20y", "25y", "all"] as const).map((r) => (
            <button
              key={r}
              onClick={() => setRange(r)}
              className={`
                px-3 py-1 text-xs font-medium rounded-md transition-all duration-200
                ${range === r ? "bg-white shadow-sm text-sky-600" : "text-gray-500 hover:text-gray-900"}
              `}
            >
              {r === "all" ? "Max" : r.toUpperCase()}
            </button>
          ))}
        </div>
      </div>

      <GDPChart key={range} data={filteredData} />
    </div>
  );
}
