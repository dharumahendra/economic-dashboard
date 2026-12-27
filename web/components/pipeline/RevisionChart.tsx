"use client";

import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useReducedMotion } from "framer-motion";
import { ChartPanel, PlotTitle, TooltipCard } from "@/components/charts/ChartParts";
import type { RevisionVersion } from "@/lib/revisions";
import { axisTick, palette } from "@/lib/theme";
import { sectors } from "@/lib/sectors";
import { formatDate, formatNumber } from "@/lib/format";

const COLOR = sectors.ekonomi.color;
const HALF_YEAR_MS = 183 * 24 * 60 * 60 * 1000;

type RevisionChartProps = { title: string; unit: string; versions: RevisionVersion[] };

export function RevisionChart({ title, unit, versions }: RevisionChartProps) {
  const reduceMotion = useReducedMotion();
  const points = versions.map((version) => ({
    ...version,
    time: Date.parse(version.knownFrom),
    plotted: unit === "USD" ? version.value / 1e9 : version.value,
  }));
  const newest = points[points.length - 1];
  const digits = unit === "USD" ? 1 : 2;

  // Steps, because a figure holds until the next release replaces it.
  return (
    <ChartPanel>
      <PlotTitle>
        {title} ({unit === "USD" ? "miliar US$" : unit})
      </PlotTitle>
      <ResponsiveContainer width="100%" height={280}>
        <LineChart data={points} margin={{ top: 12, right: 16, bottom: 0, left: 0 }}>
          <CartesianGrid vertical={false} stroke={palette.grid} />
          <XAxis
            dataKey="time"
            type="number"
            domain={[
              (min: number) => min - HALF_YEAR_MS,
              (max: number) => max + HALF_YEAR_MS,
            ]}
            tickFormatter={(time: number) => formatDate(time, "MMM yyyy")}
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
            width={64}
            tickFormatter={(value: number) => formatNumber(value, digits)}
          />
          <Tooltip
            cursor={{ stroke: palette.inkSoft, strokeWidth: 1 }}
            content={({ active, payload }) => {
              if (!active || !payload?.length) return null;
              const point = payload[0].payload as (typeof points)[number];
              return (
                <TooltipCard
                  title={`Berlaku sejak ${releaseDate(point)}`}
                  rows={[
                    {
                      key: "value",
                      label: "Angka",
                      value: point.text,
                      color: COLOR,
                      emphasis: true,
                    },
                  ]}
                />
              );
            }}
          />
          {/* The newest version still holds, so its line runs on to the edge of the plot. */}
          <ReferenceLine
            stroke={COLOR}
            strokeWidth={2}
            segment={[
              { x: newest.time, y: newest.plotted },
              { x: newest.time + HALF_YEAR_MS, y: newest.plotted },
            ]}
          />
          <Line
            type="stepAfter"
            dataKey="plotted"
            stroke={COLOR}
            strokeWidth={2}
            dot={{ r: 4, fill: COLOR, stroke: palette.surface, strokeWidth: 2 }}
            activeDot={{ r: 5, fill: COLOR, stroke: palette.surface, strokeWidth: 2 }}
            isAnimationActive={!reduceMotion}
            animationDuration={400}
          />
        </LineChart>
      </ResponsiveContainer>
    </ChartPanel>
  );
}

/** Archive releases have an approximate date, so those show no day. */
export function releaseDate({ knownFrom, estimated }: RevisionVersion) {
  return estimated
    ? `sekitar ${formatDate(knownFrom, "MMMM yyyy")}`
    : formatDate(knownFrom, "d MMMM yyyy");
}
