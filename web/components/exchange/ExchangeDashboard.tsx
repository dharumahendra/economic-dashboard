"use client";

import { useMemo, useState } from "react";
import { ExchangeChart, type RatePoint } from "./ExchangeChart";
import { SegmentedControl } from "@/components/SegmentedControl";
import { DataTable } from "@/components/charts/ChartParts";
import { RATE_RANGES, monthsFor, withinRange } from "@/lib/range";
import { formatDate, formatRupiah } from "@/lib/format";

type Range = (typeof RATE_RANGES)[number]["value"];

const JAKARTA_OFFSET_MS = 7 * 60 * 60 * 1000;

/** The last quote of each month (Jakarta time), newest first, for the table view. */
function monthEnds(points: RatePoint[]) {
  const byMonth = new Map<string, RatePoint>();
  for (const point of points) {
    const month = new Date(Date.parse(point.date) + JAKARTA_OFFSET_MS)
      .toISOString()
      .slice(0, 7);
    byMonth.set(month, point);
  }
  return [...byMonth.values()].reverse();
}

export function ExchangeDashboard({ data }: { data: RatePoint[] }) {
  const [range, setRange] = useState<Range>("1y");

  const visible = useMemo(
    () =>
      withinRange(data, (item) => Date.parse(item.date), monthsFor(RATE_RANGES, range)),
    [data, range],
  );

  return (
    <>
      <SegmentedControl
        label="Rentang waktu"
        options={RATE_RANGES}
        value={range}
        onChange={setRange}
      />
      <ExchangeChart data={visible} />
      <DataTable
        caption="Kurs rupiah terhadap dolar AS pada akhir setiap bulan"
        summary="Lihat tabel data (kurs akhir bulan)"
        columns={["Bulan", "Kurs tengah", "Kurs beli", "Kurs jual"]}
        rows={monthEnds(visible).map((item) => [
          formatDate(item.date, "MMMM yyyy"),
          formatRupiah(item.rate),
          formatRupiah(item.buyRate),
          formatRupiah(item.sellRate),
        ])}
      />
    </>
  );
}
