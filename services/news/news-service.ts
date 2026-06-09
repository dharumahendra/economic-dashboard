import { XMLParser } from "fast-xml-parser";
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

export async function getLatestNews(topic: NewsTopic): Promise<NewsItem[]> {
  try {
    const query = TOPICS[topic];
    const feedUrl = `https://news.google.com/rss/search?q=${encodeURIComponent(query)}+when:7d&hl=id-ID&gl=ID&ceid=ID:id`;

    const response = await fetch(feedUrl, { next: { revalidate: 3600 } });
    const xmlText = await response.text();

    const jsonObj = parser.parse(xmlText);
    const items = jsonObj?.rss?.channel?.item || [];

    const newsArray = Array.isArray(items) ? items : [items];

    return newsArray.slice(0, 8).map((item: any) => ({
      title: item.title || "Berita tanpa judul",
      link: item.link || "#",
      pubDate: item.pubDate || "",
      source: item.source || "Google News",
      isoDate: item.pubDate ? new Date(item.pubDate).toISOString() : "-",
    }));
  } catch (error) {
    console.error(`❌ Failed get news for ${topic}`, error);
    return [];
  }
}
