import { UnemploymentDashboard } from "@/components/unemployment/UnemployementDashboard";
import { getLatestNews } from "@/services/news/news-service";
import { NewsList } from "@/components/news/NewsList";
import { prisma } from "@/lib/prisma";

export async function SocialPage() {
  const rawUnemployment = await prisma.unemploymentData.findMany({
    orderBy: { year: "asc" },
  });

  const unemploymentData = rawUnemployment.map((item) => ({
    year: item.year,
    value: item.percentage,
    category: item.category,
    source: item.source,
  }));

  const [newsUnemployment] = await Promise.all([getLatestNews("unemployment")]);

  return (
    <>
      <div className="p-8 bg-gray-50 min-h-screen">
        <div className="max-w-5xl mx-auto space-y-12">
          <section className="bg-white p-6 rounded-xl border border-gray-100 shadow-sm">
            <div className="mb-6">
              <h2 className="text-xl font-bold text-gray-800">
                Tingkat Pengangguran Terbuka
              </h2>
              <p className="text-sm text-gray-400">
                Berdasarkan Tingkat Pendidikan Terakhir (BPS)
              </p>
            </div>
            {/* Masukkan variabel unemploymentData yang sudah dimapping */}
            <UnemploymentDashboard data={unemploymentData} />
          </section>
        </div>
      </div>
    </>
  );
}
