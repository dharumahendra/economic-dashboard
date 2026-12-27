"use client";

import { useMemo, useState } from "react";
import { MonthlyInflationChart, type Measure } from "./MonthlyInflationChart";
import { SegmentedControl } from "@/components/SegmentedControl";
import { DataTable } from "@/components/charts/ChartParts";
import type { MonthlyInflationPoint } from "@/lib/monthly-inflation";
import { MONTH_RANGES, monthsFor, withinRange } from "@/lib/range";
import { formatDate, formatPercent } from "@/lib/format";

type Range = (typeof MONTH_RANGES)[number]["value"];

const MEASURES = [
  { value: "mtm", label: "Dari bulan lalu" },
  { value: "yoy", label: "Dari tahun lalu" },
] as const satisfies readonly { value: Measure; label: string }[];

const percentOrNone = (value: number | null) =>
  value === null ? "Tidak ada data" : formatPercent(value);

export function MonthlyInflationDashboard({ data }: { data: MonthlyInflationPoint[] }) {
  const [measure, setMeasure] = useState<Measure>("mtm");
  const [range, setRange] = useState<Range>("3y");

  const visible = useMemo(
    () =>
      withinRange(data, (item) => Date.parse(item.date), monthsFor(MONTH_RANGES, range)),
    [data, range],
  );
  const points = useMemo(
    () =>
      visible.flatMap((item) => {
        const value = item[measure];
        return value === null ? [] : [{ date: item.date, value }];
      }),
    [visible, measure],
  );

  return (
    <>
      <div className="flex flex-wrap gap-x-8 gap-y-4">
        <SegmentedControl
          label="Pembanding"
          showLabel
          options={MEASURES}
          value={measure}
          onChange={setMeasure}
        />
        <SegmentedControl
          label="Rentang waktu"
          showLabel
          options={MONTH_RANGES}
          value={range}
          onChange={setRange}
        />
      </div>
      <MonthlyInflationChart data={points} measure={measure} />
      <DataTable
        caption="Inflasi bulanan Indonesia"
        columns={["Bulan", "Dari bulan lalu", "Dari tahun lalu"]}
        rows={visible
          .toReversed()
          .map((item) => [
            formatDate(item.date, "MMMM yyyy"),
            percentOrNone(item.mtm),
            percentOrNone(item.yoy),
          ])}
      />
    </>
  );
}
