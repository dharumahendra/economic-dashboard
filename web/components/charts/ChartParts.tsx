import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

export function ChartPanel({ children }: { children: ReactNode }) {
  return (
    <div className="rounded-md border border-rule bg-surface p-3 sm:p-5">
      {children}
    </div>
  );
}

/** Names a single-series plot; the title does the legend's job. */
export function PlotTitle({ children }: { children: ReactNode }) {
  return <p className="mb-2 text-sm font-medium text-ink">{children}</p>;
}

/** A short stroke of the series color, keying text that stays in ink. */
export function LineKey({ color }: { color: string }) {
  return (
    <span
      aria-hidden
      className="inline-block h-0.5 w-3.5 shrink-0 rounded-full"
      style={{ backgroundColor: color }}
    />
  );
}

export type TooltipRow = {
  key: string;
  label: string;
  value: string;
  color?: string;
  emphasis?: boolean;
};

export function TooltipCard({ title, rows }: { title: string; rows: TooltipRow[] }) {
  return (
    <div className="min-w-48 rounded-md border border-rule bg-surface px-3 py-2.5 text-ink">
      <p className="text-xs text-ink-soft">{title}</p>
      <dl className="mt-1.5 space-y-1">
        {rows.map((row) => (
          <div key={row.key} className="flex items-center justify-between gap-6">
            <dt
              className={cn(
                "flex items-center gap-2 text-xs",
                row.emphasis ? "text-ink" : "text-ink-soft",
              )}
            >
              {row.color && <LineKey color={row.color} />}
              {row.label}
            </dt>
            <dd
              className={cn(
                "text-sm tabular-nums",
                row.emphasis ? "font-bold" : "font-medium",
              )}
            >
              {row.value}
            </dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

type DataTableProps = {
  caption: string;
  summary?: string;
  columns: string[];
  /** The first cell of each row must be unique; it is used as the key. */
  rows: string[][];
};

/** The table twin of a chart, so no value is reachable only by hovering. */
export function DataTable({
  caption,
  summary = "Lihat tabel data",
  columns,
  rows,
}: DataTableProps) {
  return (
    <details className="border-t border-rule pt-4">
      <summary className="cursor-pointer text-sm font-medium text-ink-soft hover:text-ink">
        {summary}
      </summary>
      <div className="mt-3 max-h-80 overflow-auto rounded-md border border-rule bg-surface">
        <table className="w-full text-sm tabular-nums">
          <caption className="sr-only">{caption}</caption>
          <thead className="sticky top-0 bg-surface text-left text-ink-soft">
            <tr>
              {columns.map((column, index) => (
                <th
                  key={column}
                  scope="col"
                  className={cn(
                    "whitespace-nowrap border-b border-rule px-3 py-2 font-medium",
                    index > 0 && "text-right",
                  )}
                >
                  {column}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map(([first, ...rest]) => (
              <tr key={first} className="border-b border-rule last:border-0">
                <th scope="row" className="whitespace-nowrap px-3 py-1.5 text-left font-medium">
                  {first}
                </th>
                {rest.map((cell, index) => (
                  <td key={index} className="whitespace-nowrap px-3 py-1.5 text-right">
                    {cell}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  );
}
