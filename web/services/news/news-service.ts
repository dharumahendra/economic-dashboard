import { XMLParser } from "fast-xml-parser";
import { describeError } from "@/lib/errors";

const parser = new XMLParser({
  ignoreAttributes: false,
  attributeNamePrefix: "@_",
});

export interface NewsItem {
  title: string;
  link: string;
  pubDate: string;
  source: string;
  isoDate: string;
}

const TOPICS = {
  inflation: "Inflasi Indonesia",
  gdp: "Pertumbuhan ekonomi Indonesia",
  exchange: "Kurs Rupiah Dollar BI",
  unemployment: "Pengangguran Indonesia",
};

export type NewsTopic = keyof typeof TOPICS;

// Shape of one <item> after fast-xml-parser; fields can be missing in the feed.
interface RssItem {
  title?: unknown;
  link?: string;
  pubDate?: string;
  source?: string | { "#text"?: string };
}

export async function getLatestNews(topic: NewsTopic): Promise<NewsItem[]> {
  try {
    const query = TOPICS[topic];
    const feedUrl = `https://news.google.com/rss/search?q=${encodeURIComponent(query)}+when:7d&hl=id-ID&gl=ID&ceid=ID:id`;

    const response = await fetch(feedUrl, { next: { revalidate: 3600 } });
    const xmlText = await response.text();

    const jsonObj = parser.parse(xmlText);
    const items = jsonObj?.rss?.channel?.item || [];

    const newsArray: RssItem[] = Array.isArray(items) ? items : [items];

    return newsArray.slice(0, 8).map((item) => {
      // With attributes enabled the parser turns <source url="..."> into an object.
      const source: string =
        typeof item.source === "string"
          ? item.source
          : item.source?.["#text"] || "Google News";
      // Google News appends " - Source" to every title.
      const title = String(item.title ?? "Berita tanpa judul");

      return {
        title: title.endsWith(` - ${source}`)
          ? title.slice(0, -(source.length + 3))
          : title,
        link: item.link || "#",
        pubDate: item.pubDate || "",
        source,
        isoDate: item.pubDate ? new Date(item.pubDate).toISOString() : "",
      };
    });
  } catch (error) {
    console.error(`[news] failed to load "${topic}":`, describeError(error));
    return [];
  }
}
