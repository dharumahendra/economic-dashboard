"use client";

import { useMemo, useState } from "react";
import { InflationChart, type InflationPoint } from "./InflationChart";
import { SegmentedControl } from "@/components/SegmentedControl";
import { DataTable } from "@/components/charts/ChartParts";
import { YEAR_RANGES, monthsFor, withinRange } from "@/lib/range";
import { formatDate, formatPercent } from "@/lib/format";

type Range = (typeof YEAR_RANGES)[number]["value"];

export function InflationDashboard({ data }: { data: InflationPoint[] }) {
  const [range, setRange] = useState<Range>("10y");

  const visible = useMemo(
    () =>
      withinRange(data, (item) => Date.parse(item.date), monthsFor(YEAR_RANGES, range)),
    [data, range],
  );

  return (
    <>
      <SegmentedControl
        label="Rentang waktu"
        options={YEAR_RANGES}
        value={range}
        onChange={setRange}
      />
      <InflationChart data={visible} />
      <DataTable
        caption="Inflasi tahunan Indonesia"
        columns={["Tahun", "Inflasi"]}
        rows={visible
          .toReversed()
          .map((item) => [formatDate(item.date, "yyyy"), formatPercent(item.value)])}
      />
    </>
  );
}
