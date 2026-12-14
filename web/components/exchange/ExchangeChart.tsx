"use client";

import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useReducedMotion } from "framer-motion";
import { ChartPanel, PlotTitle, TooltipCard } from "@/components/charts/ChartParts";
import { axisTick, palette } from "@/lib/theme";
import { sectors } from "@/lib/sectors";
import { formatDate, formatNumber, formatRupiah } from "@/lib/format";

export type RatePoint = {
  date: string;
  rate: number;
  buyRate: number;
  sellRate: number;
};

type PlotPoint = RatePoint & { time: number };

const COLOR = sectors.ekonomi.color;
const DAY_MS = 24 * 60 * 60 * 1000;

export function ExchangeChart({ data }: { data: RatePoint[] }) {
  const reduceMotion = useReducedMotion();
  const points: PlotPoint[] = data.map((item) => ({
    ...item,
    time: Date.parse(item.date),
  }));

  // Tick labels get coarser as the visible span grows, so short ranges don't repeat one year.
  const spanDays =
    points.length > 1 ? (points[points.length - 1].time - points[0].time) / DAY_MS : 0;
  const tickPattern = spanDays <= 200 ? "d MMM" : spanDays <= 800 ? "MMM yyyy" : "yyyy";

  // A line, not an area: the y-axis doesn't start at zero, so a filled area would overstate change.
  return (
    <ChartPanel>
      <PlotTitle>Rupiah per satu dolar AS, kurs tengah</PlotTitle>
      <ResponsiveContainer width="100%" height={320}>
        <LineChart data={points} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
          <CartesianGrid vertical={false} stroke={palette.grid} />
          <XAxis
            dataKey="time"
            type="number"
            domain={["dataMin", "dataMax"]}
            tickFormatter={(time: number) => formatDate(time, tickPattern)}
            axisLine={{ stroke: palette.rule }}
            tickLine={false}
            tick={axisTick}
            tickMargin={8}
            minTickGap={40}
          />
          <YAxis
            domain={["auto", "auto"]}
            axisLine={false}
            tickLine={false}
            tick={axisTick}
            width={56}
            tickFormatter={(value: number) => formatNumber(value)}
          />
          <Tooltip
            cursor={{ stroke: palette.inkSoft, strokeWidth: 1 }}
            content={({ active, payload }) => {
              if (!active || !payload?.length) return null;
              const point = payload[0].payload as PlotPoint;
              return (
                <TooltipCard
                  title={formatDate(point.time, "d MMMM yyyy")}
                  rows={[
                    {
                      key: "rate",
                      label: "Kurs tengah",
                      value: formatRupiah(point.rate),
                      color: COLOR,
                      emphasis: true,
                    },
                    { key: "buy", label: "Kurs beli", value: formatRupiah(point.buyRate) },
                    { key: "sell", label: "Kurs jual", value: formatRupiah(point.sellRate) },
                  ]}
                />
              );
            }}
          />
          <Line
            type="monotone"
            dataKey="rate"
            stroke={COLOR}
            strokeWidth={2}
            dot={false}
            activeDot={{ r: 4, fill: COLOR, stroke: palette.surface, strokeWidth: 2 }}
            isAnimationActive={!reduceMotion}
            animationDuration={400}
          />
        </LineChart>
      </ResponsiveContainer>
    </ChartPanel>
  );
}
