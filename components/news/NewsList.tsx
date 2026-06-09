import Link from "next/link";
import { NewsItem } from "@/services/news/news-service";

interface NewsListProps {
  news: NewsItem[];
  title: string;
  icon?: React.ReactNode;
}

function formatData(isoDate: string) {
  return new Date(isoDate).toLocaleTimeString("id-ID", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function NewsList({ news, title }: NewsListProps) {
  if (news.length === 0) return null;

  return (
    <div className="bg-white rounded-xl border-gray-100 shadow-sm p-5 h-full">
      <div className="flex items-center justify-between mb-4">
        <h3 className="font-bold text-gray-800 flex items-center gap-2">
          {title}
        </h3>
        <span className="text-xs text-gray-400">Google News</span>
      </div>

      <div>
        {news.map((item, idx) => (
          <Link
            key={idx}
            href={item.link}
            target="_blank"
            className="group block border-b border-gray-50 last:border-0 pb-3 last:pb-0"
          >
            <h4 className="text-sm font-medium text-gray-700 group-hover:text-blue-600 line-clamp-2 leading-snug transition-colors">
              {item.title}
            </h4>
            <div className="mt-1.5 items-center flex justify-between text-xs text-gray-400">
              <span className="bg-gray-100 text-gray-500 py-1.5 px-0.5 rounded">
                Berita Terkini
              </span>
              <span>{formatData(item.isoDate)}</span>
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}
