"use client";

import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { format } from "date-fns";
import { id } from "date-fns/locale";

interface InflationChartProps {
  data: Array<{
    date: Date | string;
    value: number;
  }>;
}

const CustomTooltip = ({ active, payload, label }: any) => {
  if (active && payload && payload.length) {
    return (
      <div className="bg-gray-800 border border-gray-600 p-3 rounded-lg shadow-xl ring-1 ring-black/5">
        <p className="text-sm text-gray-500 mb-1">{label}</p>
        <p className="text-lg font-bold text-gray-100">
          {typeof payload[0].value === "number"
            ? payload[0].value.toFixed(2)
            : payload[0].value}
          %
        </p>
      </div>
    );
  }
  return null;
};

export function InflationChart({ data }: InflationChartProps) {
  const formattedData = data.map((item) => ({
    dateRaw:
      typeof item.date === "string" ? item.date : item.date.toISOString(),
    displayDate: format(new Date(item.date), "yyyy", { locale: id }),
    value: item.value,
  }));

  return (
    <div className="w-full md:p-6 p-4 rounded-xl border border-gray-900 shadow-sm">
      <div className="mb-6">
        <h3 className="text-lg font-semibold text-gray-800">
          Tingkat Rata-rata Inflasi (YoY)
        </h3>
        <p className="text-sm text-gray-500">
          Pergerakan inflasi tahunan Indonesia
        </p>
      </div>

      <ResponsiveContainer width="100%" height={350}>
        <AreaChart
          data={formattedData}
          margin={{ top: 10, right: 10, left: -20, bottom: 0 }}
        >
          {/* 2. GRADIENT DEFINITION */}
          <defs>
            <linearGradient id="colorInflation" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="blue-" stopOpacity={0.3} />
              <stop offset="95%" stopColor="#8b5cf6" stopOpacity={0} />
            </linearGradient>
          </defs>

          <CartesianGrid
            strokeDasharray="3 3"
            vertical={false}
            stroke="#E5E7EB"
          />

          <XAxis
            dataKey="displayDate"
            axisLine={false}
            tickLine={false}
            tick={{ fill: "#6B7280", fontSize: 12 }}
            dy={10}
          />

          <YAxis
            axisLine={false}
            tickLine={false}
            tick={{ fill: "#6B7280", fontSize: 12 }}
            tickFormatter={(value) => `${value}%`}
          />

          <Tooltip
            content={<CustomTooltip />}
            cursor={{
              stroke: "#8b5cf6",
              strokeWidth: 1,
              strokeDasharray: "4 4",
            }}
          />

          <Area
            type="monotone"
            dataKey="value"
            stroke="#8b5cf6"
            strokeWidth={3}
            fillOpacity={1}
            fill="url(#colorInflation)"
            activeDot={{ r: 6, strokeWidth: 0, fill: "#8b5cf6" }}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
