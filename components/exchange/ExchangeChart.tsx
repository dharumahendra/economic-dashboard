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

interface ExchangeRateChartProps {
  data: Array<{
    date: Date | string;
    buyRate: number;
    sellRate: number;
    rate: number;
  }>;
}

const formatRupiah = (value: number) => {
  return new Intl.NumberFormat("id-ID", {
    style: "currency",
    currency: "IDR",
    maximumFractionDigits: 0,
  }).format(value);
};

const CustomTooltip = ({ active, payload, label }: any) => {
  if (active && payload && payload.length) {
    return (
      <div className=" border border-gray-100 p-4 rounded-xl shadow-xl ring-1 ring-black/5 min-w-50">
        <p className="text-gray-500 text-sm mb-2">
          {label ? format(new Date(label), "dd MMMM yyyy", { locale: id }) : ""}
        </p>
        <div className="space-y-2">
          <div className="flex justify-between items-center pb-2 font-bold border-b ">
            <span className="text-sm">Nilai tengah</span>
            <span className="text-sm">
              {formatRupiah(payload[0].payload.rate)}
            </span>
          </div>
        </div>

        <div className="space-y-2">
          <div className="flex justify-between items-center">
            <span className="text-xs text-orange-500 font-medium">
              Kurs Jual (Bank Jual)
            </span>
            <span className="text-sm font-bold text-gray-800">
              {formatRupiah(payload[0].payload.buyRate)}
            </span>
          </div>

          <div className="flex justify-between items-center">
            <span className="text-xs textemerald-600 font-medium">
              Kurs Beli (Bank Beli)
            </span>
            <span className="text-sm font-bold text-gray-800">
              {formatRupiah(payload[0].payload.sellRate)}
            </span>
          </div>
        </div>
      </div>
    );
  }
  return null;
};

export function ExchangeChart({ data }: ExchangeRateChartProps) {
  const formattedData = data.map((item) => ({
    ...item,
    dateNum: new Date(item.date).getTime(),
    value: item.rate,
  }));

  return (
    <div className="w-full  md:p-6 p-4 rounded-xl border border-gray-900 shadow-sm">
      <div className="mb-6 flex justify-between items-end">
        <div>
          <h3 className="text-lg font-semibold text-gray-300">
            Kurs USD &rarr IDR (JISDOR/Spot)
          </h3>
          <p className="text-sm text-gray-400">
            Pergerakan nilai tukar Rupiah terhadap Dolar US
          </p>
        </div>

        <div className="text-right hidden sm:block">
          <p className="text-xs text-gray-400">Harga jual terakhir</p>
          <p className="text-xl font-bold text-orange-600">
            {formattedData.length > 0
              ? formatRupiah(formattedData[formattedData.length - 1].value)
              : "-"}
          </p>
        </div>
      </div>

      <ResponsiveContainer width="100%" height={400}>
        <AreaChart
          data={formattedData}
          margin={{ top: 10, right: 0, left: 10, bottom: 0 }}
        >
          <defs>
            <linearGradient id="colorUsd" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#F97216" stopOpacity={0.2} />
              <stop offset="95%" stopColor="'#F97216" stopOpacity={0} />
            </linearGradient>
          </defs>

          <CartesianGrid
            strokeDasharray="3 3"
            vertical={false}
            stroke="#9CA3AF"
          />

          <XAxis
            dataKey="dateNum"
            type="number"
            domain={["dataMin", "dataMax"]}
            tickFormatter={(unixTime) => format(new Date(unixTime), "yyyy")}
            axisLine={false}
            tickLine={false}
            tick={{ fill: "#9CA3AF", fontSize: 12 }}
            dy={10}
            interval="preserveStartEnd"
          />

          <YAxis
            domain={["auto", "auto"]}
            axisLine={false}
            tickLine={false}
            tick={{ fill: "#F973BB", fontSize: 12 }}
            tickFormatter={(value) => `${(value / 1000).toFixed(1)}k`}
            width={40}
          />

          <Tooltip
            content={<CustomTooltip />}
            cursor={{
              stroke: "#F97316",
              strokeWidth: 1,
              strokeDasharray: "4 4",
            }}
          />

          <Area
            type="monotone"
            dataKey="value"
            stroke="#F973BB"
            strokeWidth={2}
            strokeOpacity={1}
            fill="url(#colorUsd)"
            isAnimationActive={true}
            animationDuration={1500}
            activeDot={{ r: 6, strokeWidth: 0, fill: "#F973BB" }}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
