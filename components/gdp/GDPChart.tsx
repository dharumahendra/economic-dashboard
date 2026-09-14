"use client";

import {
  Area,
  AreaChart,
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  type TooltipContentProps,
  XAxis,
  YAxis,
} from "recharts";
import { useReducedMotion } from "framer-motion";
import { ChartPanel, PlotTitle, TooltipCard } from "@/components/charts/ChartParts";
import { axisTick, palette } from "@/lib/theme";
import { sectors } from "@/lib/sectors";
import {
  formatDate,
  formatPercent,
  formatTick,
  formatUsdLong,
  formatUsdShort,
} from "@/lib/format";

export type GDPPoint = { date: string; value: number; growth: number | null };

type PlotPoint = { year: string; value: number; growth: number | null };

const COLOR = sectors.ekonomi.color;
const MARGIN = { top: 8, right: 8, bottom: 0, left: 0 };
const ACTIVE_DOT = { r: 4, fill: COLOR, stroke: palette.surface, strokeWidth: 2 };

// Both plots share one tooltip that reads both measures for the hovered year.
function renderTooltip({ active, payload }: TooltipContentProps<number, string>) {
  if (!active || !payload?.length) return null;
  const point = payload[0].payload as PlotPoint;

  return (
    <TooltipCard
      title={point.year}
      rows={[
        { key: "value", label: "Nilai PDB", value: formatUsdLong(point.value) },
        {
          key: "growth",
          label: "Pertumbuhan riil",
          value: point.growth === null ? "Tidak ada data" : formatPercent(point.growth),
        },
      ]}
    />
  );
}

export function GDPChart({ data }: { data: GDPPoint[] }) {
  const reduceMotion = useReducedMotion();
  const points: PlotPoint[] = data.map((item) => ({
    year: formatDate(item.date, "yyyy"),
    value: item.value,
    growth: item.growth,
  }));
  const cursor = { stroke: palette.inkSoft, strokeWidth: 1 };

  // Two measures with different units get two plots, never a second y-axis.
  return (
    <ChartPanel>
      <PlotTitle>Nilai PDB (US$)</PlotTitle>
      <ResponsiveContainer width="100%" height={200}>
        <AreaChart data={points} syncId="pdb" margin={MARGIN}>
          <CartesianGrid vertical={false} stroke={palette.grid} />
          <XAxis dataKey="year" hide />
          <YAxis
            axisLine={false}
            tickLine={false}
            tick={axisTick}
            width={52}
            tickFormatter={formatUsdShort}
          />
          <Tooltip cursor={cursor} content={renderTooltip} />
          <Area
            type="monotone"
            dataKey="value"
            stroke={COLOR}
            strokeWidth={2}
            fill={COLOR}
            fillOpacity={0.1}
            activeDot={ACTIVE_DOT}
            isAnimationActive={!reduceMotion}
            animationDuration={400}
          />
        </AreaChart>
      </ResponsiveContainer>

      <div className="mt-6">
        <PlotTitle>Pertumbuhan ekonomi riil (%)</PlotTitle>
      </div>
      <ResponsiveContainer width="100%" height={220}>
        <LineChart data={points} syncId="pdb" margin={MARGIN}>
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
            width={52}
            tickFormatter={(value: number) => `${formatTick(value)}%`}
          />
          <ReferenceLine y={0} stroke={palette.inkSoft} />
          <Tooltip cursor={cursor} content={renderTooltip} />
          <Line
            type="monotone"
            dataKey="growth"
            stroke={COLOR}
            strokeWidth={2}
            dot={false}
            activeDot={ACTIVE_DOT}
            connectNulls
            isAnimationActive={!reduceMotion}
            animationDuration={400}
          />
        </LineChart>
      </ResponsiveContainer>
    </ChartPanel>
  );
}
