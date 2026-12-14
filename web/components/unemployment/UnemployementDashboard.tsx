"use client";

import { useMemo, useState } from "react";
import { UnemploymentChart } from "./UnemploymentChart";
import { SegmentedControl } from "@/components/SegmentedControl";
import { DataTable } from "@/components/charts/ChartParts";
import {
  EDUCATION_LEVELS,
  type EducationKey,
  type UnemploymentRow,
} from "@/lib/education";
import { SHORT_YEAR_RANGES, monthsFor, withinRange } from "@/lib/range";
import { formatPercent } from "@/lib/format";

type Range = (typeof SHORT_YEAR_RANGES)[number]["value"];

const EDUCATION_OPTIONS = EDUCATION_LEVELS.map(({ key, label }) => ({ value: key, label }));

type UnemploymentDashboardProps = {
  data: Array<{ year: number; category: string; value: number }>;
};

export function UnemploymentDashboard({ data }: UnemploymentDashboardProps) {
  const [level, setLevel] = useState<EducationKey>("smk");
  const [range, setRange] = useState<Range>("all");

  const rows = useMemo(() => {
    const byYear = new Map<number, UnemploymentRow>();
    for (const item of data) {
      const educationLevel = EDUCATION_LEVELS.find(
        (candidate) => candidate.category === item.category,
      );
      if (!educationLevel) continue;
      const row = byYear.get(item.year) ?? { year: item.year };
      row[educationLevel.key] = item.value;
      byYear.set(item.year, row);
    }
    const sorted = [...byYear.values()].sort((a, b) => a.year - b.year);
    return withinRange(
      sorted,
      (row) => Date.UTC(row.year, 0, 1),
      monthsFor(SHORT_YEAR_RANGES, range),
    );
  }, [data, range]);

  return (
    <>
      <div className="flex flex-wrap gap-x-10 gap-y-4">
        <SegmentedControl
          label="Pendidikan terakhir"
          showLabel
          options={EDUCATION_OPTIONS}
          value={level}
          onChange={setLevel}
        />
        <SegmentedControl
          label="Rentang waktu"
          showLabel
          options={SHORT_YEAR_RANGES}
          value={range}
          onChange={setRange}
        />
      </div>
      <UnemploymentChart rows={rows} selected={level} />
      <DataTable
        caption="Tingkat pengangguran terbuka menurut pendidikan terakhir"
        columns={["Tahun", ...EDUCATION_LEVELS.map((item) => item.label)]}
        rows={rows.toReversed().map((row) => [
          String(row.year),
          ...EDUCATION_LEVELS.map((item) => {
            const value = row[item.key];
            return value === undefined ? "Tidak ada data" : formatPercent(value);
          }),
        ])}
      />
    </>
  );
}
