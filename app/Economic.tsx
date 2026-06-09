import { prisma } from "@/lib/prisma";
import { InflationDashboard } from "@/components/inflation/InflationDashboard";
import { GDPDashboard } from "@/components/gdp/GDPDashboard";
import { ExchangeDashboard } from "@/components/exchange/ExchangeDashboard";
import { getLatestNews } from "@/services/news/news-service";
import { NewsList } from "@/components/news/NewsList";

export async function EconomicPage() {
  const rawInflation = await prisma.inflationData.findMany({
    orderBy: { date: "asc" },
  });
  const rawGDP = await prisma.gDPData.findMany({
    orderBy: { date: "asc" },
  });
  const rawRates = await prisma.exchangeRate.findMany({
    orderBy: { date: "asc" },
  });

  // Mapping data supaya sesuai dengan value nya
  const inflationData = rawInflation.map((item) => ({
    ...item,
    date: item.date.toISOString(),
  }));
  const gdpData = rawGDP.map((item) => ({
    ...item,
    date: item.date.toISOString(),
  }));
  const rateData = rawRates.map((item) => ({
    ...item,
    date: item.date.toISOString(),
    buyRate: item.buyRate,
    sellRate: item.sellRate,
    rate: item.rate,
  }));

  const [newsInflation, newsGDP, newsExchange] = await Promise.all([
    getLatestNews("inflation"),
    getLatestNews("gdp"),
    getLatestNews("exchange"),
    getLatestNews("unemployment"),
  ]);

  return (
    <section className="">
      <div className="p-8 bg-black min-h-screen">
        <div className="max-w-5xl mx-auto space-y-12">
          {/* Section 1: INFLASI */}
          <section>
            <div className="mb-3">
              <h2 className="text-xl font-bold text-gray-800">
                Tingkat Inflasi (CPI YoY)
              </h2>
              <p className="text-sm text-gray-400">
                Perubahan harga konsumen tahunan
              </p>
            </div>
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <div className="lg:col-span-2">
                <div className="bg-white p-6 rounded-xl border border-gray-100 shadow-sm">
                  <InflationDashboard data={inflationData} />
                </div>
              </div>
              <div className="lg:col-span-1">
                <NewsList news={newsInflation} title="Berita inflasi terkini" />
              </div>
            </div>
          </section>

          {/* Section 2: GDP & GROWTH */}
          <section>
            <div className="mb-4">
              <h2 className="text-xl font-bold text-gray-800">Ekonomi & PDB</h2>
            </div>
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <div className="lg:col-span-2">
                <div className="bg-white p-6 rounded-xl border border-gray-100 shadow-sm">
                  <GDPDashboard data={gdpData} />
                </div>
              </div>
              <div className="lg:col-span-1">
                <NewsList news={newsGDP} title="Ekonomi Makro" />
              </div>
            </div>
          </section>

          {/* Section 3: VALAS (Layout Diperbaiki) */}
          <section className="bg-white p-6 rounded-xl border border-gray-100 shadow-sm">
            <div className="mb-6">
              <h2 className="text-xl font-bold text-gray-800">
                Nilai Tukar Rupiah (USD to IDR)
              </h2>
              <p className="text-sm text-gray-400">
                Data Kurs JISDOR/Spot Bank Indonesia
              </p>
            </div>
            <ExchangeDashboard data={rateData} />
          </section>
        </div>
      </div>
    </section>
  );
}
