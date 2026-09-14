import type { NewsItem } from "@/services/news/news-service";
import { formatDate } from "@/lib/format";

export function NewsList({ news }: { news: NewsItem[] }) {
  return (
    <details className="border-t border-rule pt-4">
      <summary className="cursor-pointer text-sm font-medium text-ink-soft hover:text-ink">
        Berita terkait minggu ini ({news.length})
      </summary>
      {news.length === 0 ? (
        <p className="mt-3 text-sm text-ink-soft">
          Belum ada berita tentang topik ini dalam 7 hari terakhir.
        </p>
      ) : (
        <ul className="mt-2 max-w-3xl divide-y divide-rule">
          {news.map((item) => (
            <li key={item.link} className="py-3">
              <a
                href={item.link}
                target="_blank"
                rel="noopener noreferrer"
                className="font-medium text-ink underline-offset-4 hover:underline"
              >
                {item.title}
                <span className="sr-only"> (membuka tab baru)</span>
              </a>
              <p className="mt-1 text-sm text-ink-soft">
                {item.source}
                {item.isoDate && `, ${formatDate(item.isoDate, "d MMM, HH.mm")} WIB`}
              </p>
            </li>
          ))}
        </ul>
      )}
    </details>
  );
}
