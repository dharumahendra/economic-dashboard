"use client";

import { format } from "date-fns";
import {
  AreaChart,
  Area,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";

interface GDPChartProps {
  data: Array<{
    date: string;
    value: number;
    growth: number | null;
  }>;
}

const formatCurrency = (value: number) => {
  if (value >= 1e12) return `$${(value / 1e12).toFixed(1)}T`;
  if (value >= 1e9) return `$${(value / 1e9).toFixed(1)}B`;
  return `$${value}`;
};

const CustomTooltip = ({ active, payload, label }: any) => {
  if (active && payload && payload.length) {
    // Kita cari data spesifik berdasarkan dataKey biar gak salah ambil
    const gdpData = payload.find((p: any) => p.dataKey === "value");
    const growthData = payload.find((p: any) => p.dataKey === "growth");

    return (
      <div className="bg-gray-900 border border-gray-800 p-4 rounded-xl shadow-2xl text-white z-50 min-w-37.5">
        <p className="text-gray-400 text-xs mb-2">{label}</p>
        <div className="space-y-3">
          {/* Tampilkan GDP kalau ada datanya */}
          {gdpData && (
            <div>
              <p className="text-xs text-indigo-300">GDP Nominal</p>
              <p className="text-lg font-bold font-mono text-indigo-100">
                {formatCurrency(gdpData.value)}
              </p>
            </div>
          )}

          {/* Tampilkan Growth kalau ada datanya */}
          {growthData && (
            <div>
              <p className="text-xs text-emerald-300">YoY Growth</p>
              <div className="flex items-center gap-2">
                <span
                  className={`text-lg font-bold font-mono ${
                    growthData.value < 0 ? "text-red-400" : "text-emerald-400"
                  }`}
                >
                  {Number(growthData.value).toFixed(2)}%
                </span>
              </div>
            </div>
          )}
        </div>
      </div>
    );
  }
  return null;
};

export function GDPChart({ data }: GDPChartProps) {
  const formattedData = data.map((item) => ({
    ...item,
    displayDate: format(new Date(item.date), "yyyy"),
  }));

  return (
    <div className="flex flex-col gap-8 pb-10">
      {" "}
      {/* Jarak antar chart diperlebar */}
      {/* --- CHART 1: GDP NOMINAL --- */}
      <div className="h-55 w-full">
        {" "}
        {/* ✅ FIX: Pakai pixel pasti biar muncul */}
        <p className="text-sm font-semibold text-gray-500 mb-2 pl-2 border-l-4 border-blue-500">
          GDP Nominal (USD)
        </p>
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart
            data={formattedData}
            syncId="economicId"
            margin={{ top: 10, right: 10, left: -10, bottom: 0 }}
          >
            <defs>
              <linearGradient id="colorBlue" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#3B82F6" stopOpacity={0.2} />
                <stop offset="95%" stopColor="#3B82F6" stopOpacity={0} />
              </linearGradient>
            </defs>

            <CartesianGrid
              strokeDasharray="3 3"
              vertical={false}
              opacity={0.4}
            />
            <XAxis dataKey="displayDate" hide />
            <YAxis
              axisLine={false}
              tickLine={false}
              tickFormatter={formatCurrency}
              width={60}
              tick={{ fontSize: 12, fill: "#9CA3AF" }}
            />
            {/* Tooltip ditaruh di sini */}
            <Tooltip
              content={<CustomTooltip />}
              cursor={{ stroke: "#3B82F6", strokeWidth: 1 }}
            />
            <Area
              type="monotone"
              dataKey="value"
              stroke="#3B82F6"
              fill="url(#colorBlue)"
              strokeWidth={3}
              activeDot={{ r: 6, strokeWidth: 0, fill: "#3B82F6" }}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
      {/* --- CHART 2: GROWTH --- */}
      <div className="h-55 w-full">
        {" "}
        {/* ✅ FIX: Tinggi chart bawah lebih pendek dikit biar proporsional */}
        <p className="text-sm font-semibold text-gray-500 mb-2 pl-2 border-l-4 border-orange-500">
          YoY Growth (%)
        </p>
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart
            data={formattedData}
            syncId="economicId"
            margin={{ top: 10, right: 10, left: -10, bottom: 0 }}
          >
            <defs>
              <linearGradient id="colorBlue" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#3B82F6" stopOpacity={0.2} />
                <stop offset="95%" stopColor="#3B82F6" stopOpacity={0} />
              </linearGradient>
            </defs>

            <CartesianGrid
              strokeDasharray="3 3"
              vertical={false}
              opacity={0.4}
            />
            <XAxis
              dataKey="displayDate"
              axisLine={false}
              tickLine={false}
              tick={{ fontSize: 12, fill: "#9CA3AF" }}
              dy={10}
            />
            <YAxis
              axisLine={false}
              tickLine={false}
              tickFormatter={(v) => `${v}%`}
              width={60}
              tick={{ fontSize: 12, fill: "#9CA3AF" }}
            />
            {/* Tooltip ditaruh di sini juga biar sync */}
            <Tooltip
              content={<CustomTooltip />}
              cursor={{ stroke: "#F59E0B", strokeWidth: 1 }}
            />
            <Line
              type="monotone"
              dataKey="growth"
              stroke="#F59E0B"
              strokeWidth={3}
              dot={false}
              activeDot={{ r: 6, strokeWidth: 0, fill: "#F59E0B" }}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
