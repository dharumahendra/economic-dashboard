"use client";

import { useId } from "react";
import { cn } from "@/lib/utils";

type SegmentedControlProps<V extends string> = {
  label: string;
  /** Show the label above the buttons; otherwise it is only announced. */
  showLabel?: boolean;
  options: readonly { value: V; label: string }[];
  value: V;
  onChange: (value: V) => void;
};

export function SegmentedControl<V extends string>({
  label,
  showLabel = false,
  options,
  value,
  onChange,
}: SegmentedControlProps<V>) {
  const labelId = useId();

  return (
    <div className="flex flex-col gap-2">
      <span id={labelId} className={showLabel ? "text-sm text-ink-soft" : "sr-only"}>
        {label}
      </span>
      <div role="group" aria-labelledby={labelId} className="flex flex-wrap gap-1.5">
        {options.map((option) => {
          const selected = option.value === value;
          return (
            <button
              key={option.value}
              type="button"
              aria-pressed={selected}
              onClick={() => onChange(option.value)}
              className={cn(
                "rounded-md border px-3 py-1.5 text-sm font-medium transition-colors",
                selected
                  ? "border-ink bg-ink text-paper"
                  : "border-rule text-ink-soft hover:border-ink-soft hover:text-ink",
              )}
            >
              {option.label}
            </button>
          );
        })}
      </div>
    </div>
  );
}
