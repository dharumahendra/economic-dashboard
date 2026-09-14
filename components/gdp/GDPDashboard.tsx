"use client";

import { useMemo, useState } from "react";
import { GDPChart, type GDPPoint } from "./GDPChart";
import { SegmentedControl } from "@/components/SegmentedControl";
import { DataTable } from "@/components/charts/ChartParts";
import { YEAR_RANGES, monthsFor, withinRange } from "@/lib/range";
import { formatDate, formatPercent, formatUsdLong } from "@/lib/format";

type Range = (typeof YEAR_RANGES)[number]["value"];

export function GDPDashboard({ data }: { data: GDPPoint[] }) {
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
      <GDPChart data={visible} />
      <DataTable
        caption="Produk domestik bruto Indonesia"
        columns={["Tahun", "Nilai PDB", "Pertumbuhan riil"]}
        rows={visible
          .toReversed()
          .map((item) => [
            formatDate(item.date, "yyyy"),
            formatUsdLong(item.value),
            item.growth === null ? "Tidak ada data" : formatPercent(item.growth),
          ])}
      />
    </>
  );
}
