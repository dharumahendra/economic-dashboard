"use client";

import { useState, useMemo } from "react";
import { UnemploymentChart } from "./UnemploymentChart";
import { AnimatePresence, motion } from "framer-motion";

interface DashboardProps {
  data: Array<{
    year: number;
    value: number; // percentage
    category: string;
    source: string;
  }>;
}

type TimeRange = "3y" | "5y" | "10y" | "All";
type CategoryChoice =
  | "Tidak/Belum Pernah Sekolah/Belum Tamat & Tamat SD"
  | "SMP"
  | "SMK"
  | "SMA"
  | "Diploma"
  | "Universitas"
  | "Rata-rata";

const CATEGORY_MAP: Record<string, string> = {
  "Tidak Sekolah": "Tidak/Belum Pernah Sekolah/Belum Tamat & Tamat SD",
  SMK: "SMA Kejuruan",
  SMP: "SMP",
  SMA: "SMA umum",
  Diploma: "Diploma I/II/III",
  Universitas: "Universitas",
};

export function UnemploymentDashboard({ data }: DashboardProps) {
  const [range, setRange] = useState<TimeRange>("5y");
  const [activeCategoryLabel, setActiveCategoryLabel] = useState<string>("SMP");

  const processedData = useMemo(() => {
    let cutOfYear = 0;
    const currentYear = new Date().getFullYear();

    if (range !== "All") {
      const yearsToSubtract = parseInt(range.replace("y", ""));
      cutOfYear = currentYear - yearsToSubtract;
    }

    const dbCategoryName =
      CATEGORY_MAP[activeCategoryLabel] || activeCategoryLabel;

    const filtered = data.filter((item) => {
      const isCategoryMatch = item.category === dbCategoryName;
      const isYearMatch = item.year >= cutOfYear;
      return isCategoryMatch && isYearMatch;
    });

    return filtered.sort((a, b) => a.year - b.year);

    //   const yearsToSubtract = parseInt(range.replace("y", "")) + 1;
    //   cutOfYear = currentYear - yearsToSubtract;

    //   return data.filter((item) => {
    //     const itemYear = new Date(item.year).getFullYear();
    //     return itemYear > cutOfYear;
    // });
  }, [range, data, activeCategoryLabel]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div className="flex flex-wrap gap-1 bg-gray-100 p-1 rounded-lg">
          {Object.keys(CATEGORY_MAP).map((label) => (
            <button
              key={label}
              onClick={() => setActiveCategoryLabel(label)}
              className={`px-3 py-1.5 text-xs font-medium rounded-md transition-all duration-200 ${
                activeCategoryLabel === label
                  ? "bg-white text-blue-600 shadow-sm ring-1 ring-black/5"
                  : "text-gray-500 hover:text-gray-900 hover:bg-gray-200"
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        <div className="bg-gray-100 p-1 rounded-lg">
          {(["3y", "5y", "10y", "All"] as const).map((r) => (
            <button
              key={r}
              onClick={() => setRange(r)}
              className={`px-3 gap-10 py-1 text-xs font-medium rounded-md transition-all duration-200 ${
                range === r
                  ? "bg-white text-violet-600 shadow-sm ring-1 ring-black/5"
                  : "text-gray-500 hover:text-gray-900 hover:bg-gray-200"
              }`}
            >
              {r === "All" ? "Max" : r.toUpperCase()}
            </button>
          ))}
        </div>
      </div>

      <AnimatePresence mode="wait">
        <motion.div
          key={` ${activeCategoryLabel}`}
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -10 }}
          transition={{ duration: 0.3 }}
        >
          <UnemploymentChart
            data={processedData}
            title={`Tingkat Pengangguran: ${activeCategoryLabel}`}
          />
        </motion.div>
      </AnimatePresence>
    </div>
  );
}
