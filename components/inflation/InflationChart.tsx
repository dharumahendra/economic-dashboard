"use client";

import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useReducedMotion } from "framer-motion";
import { ChartPanel, PlotTitle, TooltipCard } from "@/components/charts/ChartParts";
import { axisTick, palette } from "@/lib/theme";
import { sectors } from "@/lib/sectors";
import { formatDate, formatPercent, formatTick } from "@/lib/format";

export type InflationPoint = { date: string; value: number };

const COLOR = sectors.ekonomi.color;

export function InflationChart({ data }: { data: InflationPoint[] }) {
  const reduceMotion = useReducedMotion();
  const points = data.map((item) => ({
    year: formatDate(item.date, "yyyy"),
    value: item.value,
  }));

  return (
    <ChartPanel>
      <PlotTitle>Inflasi per tahun (%)</PlotTitle>
      <ResponsiveContainer width="100%" height={320}>
        <AreaChart data={points} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
          <CartesianGrid vertical={false} stroke={palette.grid} />
          <XAxis
            dataKey="year"
            axisLine={{ stroke: palette.rule }}
            tickLine={false}
            tick={axisTick}
            tickMargin={8}
            minTickGap={24}
          />
          <YAxis
            axisLine={false}
            tickLine={false}
            tick={axisTick}
            width={44}
            tickFormatter={(value: number) => `${formatTick(value)}%`}
          />
          <Tooltip
            cursor={{ stroke: palette.inkSoft, strokeWidth: 1 }}
            content={({ active, payload, label }) =>
              active && payload?.length ? (
                <TooltipCard
                  title={String(label)}
                  rows={[
                    {
                      key: "value",
                      label: "Inflasi",
                      value: formatPercent(Number(payload[0].value)),
                      color: COLOR,
                      emphasis: true,
                    },
                  ]}
                />
              ) : null
            }
          />
          <Area
            type="monotone"
            dataKey="value"
            stroke={COLOR}
            strokeWidth={2}
            fill={COLOR}
            fillOpacity={0.1}
            activeDot={{ r: 4, fill: COLOR, stroke: palette.surface, strokeWidth: 2 }}
            isAnimationActive={!reduceMotion}
            animationDuration={400}
          />
        </AreaChart>
      </ResponsiveContainer>
    </ChartPanel>
  );
}
