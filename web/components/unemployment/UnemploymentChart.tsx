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
import { ChartPanel, LineKey, TooltipCard } from "@/components/charts/ChartParts";
import {
  EDUCATION_LEVELS,
  type EducationKey,
  type UnemploymentRow,
} from "@/lib/education";
import { axisTick, palette } from "@/lib/theme";
import { sectors } from "@/lib/sectors";
import { formatPercent, formatTick } from "@/lib/format";

const COLOR = sectors.sosial.color;

type UnemploymentChartProps = {
  rows: UnemploymentRow[];
  selected: EducationKey;
};

// Focus + context: the selected level in the sector color, the rest in gray behind it.
export function UnemploymentChart({ rows, selected }: UnemploymentChartProps) {
  const reduceMotion = useReducedMotion();
  const selectedLevel =
    EDUCATION_LEVELS.find((level) => level.key === selected) ?? EDUCATION_LEVELS[0];
  const otherLevels = EDUCATION_LEVELS.filter((level) => level.key !== selected);

  return (
    <ChartPanel>
      <ul className="mb-3 flex flex-wrap gap-x-5 gap-y-1 text-sm" aria-label="Keterangan grafik">
        <li className="flex items-center gap-2 font-medium text-ink">
          <LineKey color={COLOR} />
          Lulusan {selectedLevel.label}
        </li>
        <li className="flex items-center gap-2 text-ink-soft">
          <LineKey color={palette.context} />
          Jenjang pendidikan lain
        </li>
      </ul>
      <ResponsiveContainer width="100%" height={320}>
        <LineChart data={rows} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
          <CartesianGrid vertical={false} stroke={palette.grid} />
          <XAxis
            dataKey="year"
            axisLine={{ stroke: palette.rule }}
            tickLine={false}
            tick={axisTick}
            tickMargin={8}
            minTickGap={16}
          />
          <YAxis
            domain={[0, "auto"]}
            axisLine={false}
            tickLine={false}
            tick={axisTick}
            width={44}
            tickFormatter={(value: number) => `${formatTick(value)}%`}
          />
          <Tooltip
            cursor={{ stroke: palette.inkSoft, strokeWidth: 1 }}
            content={({ active, payload, label }) => {
              if (!active || !payload?.length) return null;
              const row = payload[0].payload as UnemploymentRow;
              const levels = EDUCATION_LEVELS.flatMap((level) => {
                const value = row[level.key];
                return value === undefined ? [] : [{ level, value }];
              }).sort((a, b) => b.value - a.value);

              return (
                <TooltipCard
                  title={`Tahun ${label}`}
                  rows={levels.map(({ level, value }) => ({
                    key: level.key,
                    label: level.label,
                    value: formatPercent(value),
                    color: level.key === selected ? COLOR : palette.context,
                    emphasis: level.key === selected,
                  }))}
                />
              );
            }}
          />
          {otherLevels.map((level) => (
            <Line
              key={level.key}
              type="monotone"
              dataKey={level.key}
              stroke={palette.context}
              strokeWidth={1.5}
              dot={false}
              activeDot={false}
              isAnimationActive={false}
            />
          ))}
          {/* Rendered last so it sits above the context lines. */}
          <Line
            key={selected}
            type="monotone"
            dataKey={selected}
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
