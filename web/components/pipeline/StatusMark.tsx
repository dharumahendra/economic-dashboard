import { CircleCheck, CircleX, TriangleAlert } from "lucide-react";
import type { Health } from "@/lib/pipeline";

const MARKS = {
  ok: { Icon: CircleCheck, color: "text-good" },
  warning: { Icon: TriangleAlert, color: "text-warning" },
  error: { Icon: CircleX, color: "text-critical" },
} as const;

/** The icon and the words carry the status; the color only repeats it. */
export function StatusMark({ health, label }: { health: Health; label: string }) {
  const { Icon, color } = MARKS[health];
  return (
    <span className="inline-flex items-center gap-1.5 whitespace-nowrap align-bottom text-ink">
      <Icon aria-hidden className={`size-[1.15em] shrink-0 ${color}`} />
      {label}
    </span>
  );
}
