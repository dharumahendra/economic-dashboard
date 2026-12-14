import type { ReactNode } from "react";
import type { NewsItem } from "@/services/news/news-service";
import { NewsList } from "@/components/news/NewsList";

type IndicatorSectionProps = {
  id: string;
  title: string;
  description: string;
  sources: string[];
  stat?: { value: string; caption: string };
  news: NewsItem[];
  children: ReactNode;
};

export function IndicatorSection({
  id,
  title,
  description,
  sources,
  stat,
  news,
  children,
}: IndicatorSectionProps) {
  const headingId = `${id}-judul`;

  return (
    <section
      id={id}
      aria-labelledby={headingId}
      className="scroll-mt-20 border-t border-rule pt-10"
    >
      <div className="flex flex-col gap-6 sm:flex-row sm:items-end sm:justify-between">
        <div className="max-w-xl">
          <h2 id={headingId} className="text-2xl font-bold text-ink">
            {title}
          </h2>
          <p className="mt-2 text-ink-soft">{description}</p>
          {sources.length > 0 && (
            <p className="mt-1 text-sm text-ink-soft">
              Sumber: {sources.join(", ")}
            </p>
          )}
        </div>
        {stat && (
          <p className="shrink-0 sm:text-right">
            <span className="block text-4xl font-extrabold tracking-tight text-ink">
              {stat.value}
            </span>
            <span className="mt-1 block text-sm text-ink-soft">
              {stat.caption}
            </span>
          </p>
        )}
      </div>
      <div className="mt-6 space-y-4">
        {children}
        <NewsList news={news} />
      </div>
    </section>
  );
}
