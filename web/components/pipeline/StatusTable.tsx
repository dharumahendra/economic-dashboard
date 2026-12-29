import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

type StatusTableProps = {
  caption: string;
  columns: { label: string; numeric?: boolean }[];
  rows: { key: string; cells: ReactNode[] }[];
};

export function StatusTable({ caption, columns, rows }: StatusTableProps) {
  return (
    <div
      role="region"
      aria-label={caption}
      tabIndex={0}
      className="max-h-[28rem] overflow-auto rounded-md border border-rule bg-surface"
    >
      <table className="w-full text-sm tabular-nums">
        <caption className="sr-only">{caption}</caption>
        <thead className="sticky top-0 bg-surface text-left text-ink-soft">
          <tr>
            {columns.map(({ label, numeric }) => (
              <th
                key={label}
                scope="col"
                className={cn(
                  "whitespace-nowrap border-b border-rule px-4 py-2.5 font-medium",
                  numeric && "text-right",
                )}
              >
                {label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map(({ key, cells: [first, ...rest] }) => (
            <tr key={key} className="border-b border-rule last:border-0">
              <th scope="row" className="whitespace-nowrap px-4 py-2.5 text-left font-medium">
                {first}
              </th>
              {rest.map((cell, index) => (
                <td
                  key={index}
                  className={cn("px-4 py-2.5", columns[index + 1].numeric && "whitespace-nowrap text-right")}
                >
                  {cell}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
