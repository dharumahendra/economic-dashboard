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

  // Mapping data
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
  ]);

  return (
    <section className="bg-black min-h-screen text-white pt-24 pb-20 px-4 md:px-8 selection:bg-white/30">
      <div className="max-w-6xl mx-auto space-y-20">
        
        {/* Header */}
        <div className="border-b border-white/10 pb-8">
          <h1 className="text-4xl md:text-5xl lato-black tracking-tight mb-3">
            Indikator Ekonomi
          </h1>
          <p className="text-gray-400 text-lg lato-regular">
            Pantau pergerakan inflasi, pertumbuhan PDB, dan nilai tukar Rupiah.
          </p>
        </div>

        {/* ================= SECTION 1: INFLASI ================= */}
        <section>
          <div className="mb-6">
            <h2 className="text-2xl lato-bold tracking-tight text-gray-200">
              Tingkat Inflasi (CPI YoY)
            </h2>
            <p className="text-sm text-gray-500 mt-1 font-mono uppercase tracking-widest">
              / Perubahan Harga Konsumen
            </p>
          </div>
          
          {/* Box Chart */}
          <div className="bg-zinc-900/30 p-6 md:p-8 rounded-2xl border border-white/10 mb-4">
            <InflationDashboard data={inflationData} />
          </div>

          {/* Tombol Berita (Tanpa Javascript) */}
          <details className="group">
            <summary className="flex items-center gap-2 cursor-pointer list-none w-fit text-sm font-medium text-gray-500 hover:text-white transition-colors">
              <span className="group-open:hidden border border-white/10 rounded-full p-1 bg-white/5">
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                </svg>
              </span>
              <span className="hidden group-open:block border border-white/10 rounded-full p-1 bg-white/5">
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 15l7-7 7 7" />
                </svg>
              </span>
              <span className="lato-regular">Lihat berita terkait terbaru</span>
            </summary>
            
            {/* Box Berita yang akan muncul saat di-klik */}
            <div className="mt-4 bg-zinc-900/10 p-6 rounded-2xl border border-white/5 border-dashed">
              <NewsList news={newsInflation} title="Berita Inflasi Terkini" />
            </div>
          </details>
        </section>

        {/* ================= SECTION 2: GDP ================= */}
        <section>
          <div className="mb-6">
            <h2 className="text-2xl lato-bold tracking-tight text-gray-200">
              Produk Domestik Bruto (PDB)
            </h2>
            <p className="text-sm text-gray-500 mt-1 font-mono uppercase tracking-widest">
              / Pertumbuhan Ekonomi Nasional
            </p>
          </div>
          
          <div className="bg-zinc-900/30 p-6 md:p-8 rounded-2xl border border-white/10 mb-4">
            <GDPDashboard data={gdpData} />
          </div>

          <details className="group">
            <summary className="flex items-center gap-2 cursor-pointer list-none w-fit text-sm font-medium text-gray-500 hover:text-white transition-colors">
              <span className="group-open:hidden border border-white/10 rounded-full p-1 bg-white/5">
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                </svg>
              </span>
              <span className="hidden group-open:block border border-white/10 rounded-full p-1 bg-white/5">
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 15l7-7 7 7" />
                </svg>
              </span>
              <span className="lato-regular">Lihat berita terkait terbaru</span>
            </summary>
            
            <div className="mt-4 bg-zinc-900/10 p-6 rounded-2xl border border-white/5 border-dashed">
              <NewsList news={newsGDP} title="Berita Ekonomi Makro" />
            </div>
          </details>
        </section>

        {/* ================= SECTION 3: VALAS ================= */}
        <section>
          <div className="mb-6">
            <h2 className="text-2xl lato-bold tracking-tight text-gray-200">
              Nilai Tukar Rupiah (USD to IDR)
            </h2>
            <p className="text-sm text-gray-500 mt-1 font-mono uppercase tracking-widest">
              / JISDOR & Spot Bank Indonesia
            </p>
          </div>
          
          <div className="bg-zinc-900/30 p-6 md:p-8 rounded-2xl border border-white/10 mb-4">
            <ExchangeDashboard data={rateData} />
          </div>

          <details className="group">
            <summary className="flex items-center gap-2 cursor-pointer list-none w-fit text-sm font-medium text-gray-500 hover:text-white transition-colors">
              <span className="group-open:hidden border border-white/10 rounded-full p-1 bg-white/5">
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                </svg>
              </span>
              <span className="hidden group-open:block border border-white/10 rounded-full p-1 bg-white/5">
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 15l7-7 7 7" />
                </svg>
              </span>
              <span className="lato-regular">Lihat berita terkait terbaru</span>
            </summary>
            
            <div className="mt-4 bg-zinc-900/10 p-6 rounded-2xl border border-white/5 border-dashed">
              <NewsList news={newsExchange} title="Berita Nilai Tukar Terkini" />
            </div>
          </details>
        </section>

      </div>
    </section>
  );
}