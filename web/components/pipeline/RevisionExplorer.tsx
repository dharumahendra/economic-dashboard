"use client";

import { useId, useState } from "react";
import { RevisionChart, releaseDate } from "./RevisionChart";
import { DataTable } from "@/components/charts/ChartParts";
import type { RevisedSeries } from "@/lib/revisions";

export function RevisionExplorer({ series }: { series: RevisedSeries[] }) {
  const [seriesId, setSeriesId] = useState(series[0].id);
  const selected = series.find((item) => item.id === seriesId) ?? series[0];
  const [periodKey, setPeriodKey] = useState(selected.mostRevised);
  const period =
    selected.periods.find((item) => item.key === periodKey) ?? selected.periods[0];

  const { versions } = period;
  const title = `${selected.name}, ${period.label}`;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-x-6 gap-y-4">
        <Select
          label="Indikator"
          value={selected.id}
          options={series.map(({ id, name }) => ({ value: id, label: name }))}
          onChange={(id) => {
            setSeriesId(id);
            setPeriodKey(series.find((item) => item.id === id)?.mostRevised ?? "");
          }}
        />
        <Select
          label="Periode"
          value={period.key}
          options={selected.periods.map(({ key, label }) => ({ value: key, label }))}
          onChange={setPeriodKey}
        />
      </div>
      <p className="max-w-prose">
        Angka {period.label} pertama tercatat <strong>{versions[0].text}</strong> dan sekarang{" "}
        <strong>{versions[versions.length - 1].text}</strong>, setelah {versions.length - 1} kali
        berubah.
      </p>
      <RevisionChart title={title} unit={selected.unit} versions={versions} />
      <DataTable
        caption={`Versi angka ${title}`}
        columns={["Berlaku sejak", "Angka"]}
        rows={versions.toReversed().map((version) => [releaseDate(version), version.text])}
      />
    </div>
  );
}

type SelectProps = {
  label: string;
  value: string;
  options: { value: string; label: string }[];
  onChange: (value: string) => void;
};

function Select({ label, value, options, onChange }: SelectProps) {
  const id = useId();
  return (
    <div className="flex max-w-full flex-col gap-2">
      <label htmlFor={id} className="text-sm text-ink-soft">
        {label}
      </label>
      <select
        id={id}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className="max-w-full rounded-md border border-rule bg-surface px-3 py-2 text-sm font-medium text-ink hover:border-ink-soft"
      >
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    </div>
  );
}
