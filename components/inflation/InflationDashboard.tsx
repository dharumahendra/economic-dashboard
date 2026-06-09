"use client";

import { useState, useMemo } from "react";
import { InflationChart } from "./InflationChart";
import { AnimatePresence, motion } from "framer-motion";

interface DashboardProps {
  data: Array<{
    date: string;
    value: number;
    category?: string;
    source?: string;
  }>;
}

type TimeRange = "5y" | "10y" | "15y" | "20y" | "25y" | "All";

export function InflationDashboard({ data }: DashboardProps) {
  const [range, setRange] = useState<TimeRange>("5y");

  const filterData = useMemo(() => {
    if (range === "All") return data;

    const currentYear = new Date().getFullYear();
    const yearsToSubtract = parseInt(range.replace("y", "")) + 1;
    const cutOfYear = currentYear - yearsToSubtract;

    return data.filter((item) => {
      const itemYear = new Date(item.date).getFullYear();
      return itemYear > cutOfYear;
    });
  }, [range, data]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row justify-between items-center gap-4">
        <div></div>
        <div className="bg-gray-100 p-1 rounded-lg space-x-1 flex items-center">
          {(["5y", "10y", "15y", "20y", "25y", "All"] as const).map((r) => (
            <button
              key={r}
              onClick={() => setRange(r)}
              className={`px-3 py-1 text-xs font-medium rounded-md transition-all duration-200 ${
                range === r
                  ? "bg-white text-violet-600 shadow-sm ring-1 ring-black/5"
                  : "text-gray-500 hover:text-gray-900 hover:bg-gray-200/50"
              }`}
            >
              {r === "All" ? "Max" : r.toUpperCase()}
            </button>
          ))}
        </div>
      </div>

      <InflationChart data={filterData} />

      <AnimatePresence mode="wait">
        <motion.div
          key={range}
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.5, ease: "easeInOut" }}
          className="text-center text-xs text-gray-400 mt-4"
        >
          Menampilkan data dari tahun{" "}
          {new Date(filterData[0]?.date || Date.now()).getFullYear()} sampai{" "}
          {new Date(
            filterData[filterData.length - 1]?.date || Date.now(),
          ).getFullYear()}
        </motion.div>
      </AnimatePresence>
    </div>
  );
}
