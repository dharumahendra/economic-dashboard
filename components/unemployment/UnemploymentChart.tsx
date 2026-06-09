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

interface UnemploymentChartProps {
  title?: string;
  data: Array<{
    year: number;
    value: number;
  }>;
}

const CustomTooltip = ({ active, payload, label }: any) => {
  if (active && payload && payload.length) {
    return (
      <div className="bg-white border border-gray-100 rounded-xl p-3 shadow-xl ring-1 ring-black/5 min-w-37.5">
        <p className="text-sm text-gray-500 mb-1">Tahun {label}</p>
        <div className="flex items-center gap-2">
          <div className="w-2 h-2 rounded-full bg-blue-500"></div>
          <p className="text-lg text-gray-900 font-bold">
            {typeof payload[0].value === "number"
              ? payload[0].value.toFixed(2)
              : payload[0].value}
          </p>
        </div>
      </div>
    );
  }
  return null;
};

export function UnemploymentChart({ data, title }: UnemploymentChartProps) {
  return (
    <div className="w-full bg-white md:p-6 p-4 rounded-xl border border-gray-100 shadow-sm">
      <div className="mb-6">
        <h3 className="text-lg font-semibold text-gray-800">
          {title || "Persentage Tingkat Pengangguran"}
        </h3>
        <p className="text-sm text-gray-500">Berdasarkan tingkat pendidikan</p>
      </div>

      <div className="h-87.5 w-full">
        <ResponsiveContainer>
          <AreaChart
            data={data}
            margin={{ top: 10, right: 10, left: -20, bottom: 0 }}
          >
            <defs>
              <linearGradient>
                <stop offset="5%" stopColor="#3B82F6" stopOpacity={0.3} />
                <stop offset="95%" stopColor="#3B82F6" stopOpacity={0} />
              </linearGradient>
            </defs>

            <CartesianGrid
              strokeDasharray="3 3"
              vertical={false}
              stroke="#F3F4F6"
            />

            <XAxis
              dataKey="year"
              axisLine={false}
              tickLine={false}
              tick={{ fill: "#9CA3AF", fontSize: 12 }}
              domain={["dataMin", "dataMax"]}
              dy={10}
            />

            <YAxis
              axisLine={false}
              tickLine={false}
              tick={{ fill: "#9CA3AF", fontSize: 12 }}
              domain={[0, "auto"]}
              tickFormatter={(value) => `${value}%`}
              dx={-5}
            />

            <Tooltip
              content={<CustomTooltip />}
              cursor={{
                stroke: "#3B82F6",
                strokeWidth: 1,
                strokeDasharray: "4 4",
              }}
            />

            <Area
              type="monotone"
              dataKey="value"
              stroke="#3B82F6"
              strokeWidth={3}
              fillOpacity={1}
              fill="url(#colorUnemployment)"
              activeDot={{ r: 6, strokeWidth: 0, fill: "#2563EB" }}
              animationDuration={1500}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
