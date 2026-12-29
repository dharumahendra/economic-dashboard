"use client";

import {
  Bar,
  BarChart,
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
import { formatDate, formatPercent, formatTick } from "@/lib/format";

export type Measure = "mtm" | "yoy";
export type MeasurePoint = { date: string; value: number };

const COLOR = sectors.ekonomi.color;
const MARGIN = { top: 8, right: 8, bottom: 0, left: 0 };

const TITLES: Record<Measure, string> = {
  mtm: "Perubahan harga dibanding bulan sebelumnya (%)",
  yoy: "Perubahan harga dibanding bulan yang sama tahun lalu (%)",
};

function renderTooltip({ active, payload }: TooltipContentProps) {
  if (!active || !payload?.length) return null;
  const point = payload[0].payload as MeasurePoint;
  return (
    <TooltipCard
      title={formatDate(point.date, "MMMM yyyy")}
      rows={[
        {
          key: "value",
          label: "Inflasi",
          value: formatPercent(point.value),
          color: COLOR,
          emphasis: true,
        },
      ]}
    />
  );
}

export function MonthlyInflationChart({
  data,
  measure,
}: {
  data: MeasurePoint[];
  measure: Measure;
}) {
  const reduceMotion = useReducedMotion();
  const animation = { isAnimationActive: !reduceMotion, animationDuration: 400 };

  const axes = (
    <>
      <CartesianGrid vertical={false} stroke={palette.grid} />
      <XAxis
        dataKey="date"
        tickFormatter={(date: string) => formatDate(date, "MMM yyyy")}
        axisLine={{ stroke: palette.rule }}
        tickLine={false}
        tick={axisTick}
        tickMargin={8}
        minTickGap={32}
      />
      <YAxis
        axisLine={false}
        tickLine={false}
        tick={axisTick}
        width={52}
        tickFormatter={(value: number) => `${formatTick(value)}%`}
      />
      <ReferenceLine y={0} stroke={palette.inkSoft} />
    </>
  );

  // Month to month goes up and down around zero, so bars; year on year is a level, so a line.
  return (
    <ChartPanel>
      <PlotTitle>{TITLES[measure]}</PlotTitle>
      <ResponsiveContainer width="100%" height={320}>
        {measure === "mtm" ? (
          <BarChart data={data} margin={MARGIN} barCategoryGap={2}>
            {axes}
            <Tooltip cursor={{ fill: palette.grid }} content={renderTooltip} />
            <Bar
              dataKey="value"
              fill={COLOR}
              maxBarSize={24}
              radius={[4, 4, 0, 0]}
              {...animation}
            />
          </BarChart>
        ) : (
          <LineChart data={data} margin={MARGIN}>
            {axes}
            <Tooltip
              cursor={{ stroke: palette.inkSoft, strokeWidth: 1 }}
              content={renderTooltip}
            />
            <Line
              type="monotone"
              dataKey="value"
              stroke={COLOR}
              strokeWidth={2}
              dot={false}
              activeDot={{ r: 4, fill: COLOR, stroke: palette.surface, strokeWidth: 2 }}
              {...animation}
            />
          </LineChart>
        )}
      </ResponsiveContainer>
    </ChartPanel>
  );
}
