import { prisma } from "@/lib/prisma";
import { getLatestNews } from "@/services/news/news-service";
import { getExchangeRates } from "@/lib/exchange-rates";
import { getMonthlyInflation } from "@/lib/monthly-inflation";
import { MonthlyInflationDashboard } from "@/components/inflation/MonthlyInflationDashboard";
import { InflationDashboard } from "@/components/inflation/InflationDashboard";
import { GDPDashboard } from "@/components/gdp/GDPDashboard";
import { ExchangeDashboard } from "@/components/exchange/ExchangeDashboard";
import { IndicatorSection } from "@/components/IndicatorSection";
import { PageHeader } from "@/components/PageHeader";
import { sectors } from "@/lib/sectors";
import { formatDate, formatPercent, formatRupiah } from "@/lib/format";
import { unique } from "@/lib/utils";

export async function EconomicPage() {
  const [
    rawInflation,
    monthlyInflation,
    rawGDP,
    rates,
    newsInflation,
    newsGDP,
    newsExchange,
  ] = await Promise.all([
      prisma.inflationData.findMany({ orderBy: { date: "asc" } }),
      getMonthlyInflation(),
      prisma.gDPData.findMany({ orderBy: { date: "asc" } }),
      getExchangeRates(),
      getLatestNews("inflation"),
      getLatestNews("gdp"),
      getLatestNews("exchange"),
    ]);

  // Send the client only the fields the charts read.
  const inflationData = rawInflation.map(({ date, value }) => ({
    date: date.toISOString(),
    value,
  }));
  const gdpData = rawGDP.map(({ date, value, growth }) => ({
    date: date.toISOString(),
    value,
    growth,
  }));
  const rateData = rates.rates;

  const latestMonth = monthlyInflation.findLast((item) => item.mtm !== null);
  const latestInflation = rawInflation.at(-1);
  const latestGrowth = rawGDP.findLast((item) => item.growth !== null);
  const latestRate = rateData.at(-1);

  return (
    <div className="mx-auto max-w-6xl px-4 pb-24 pt-12 sm:px-6">
      <PageHeader
        title={sectors.ekonomi.name}
        description={`${sectors.ekonomi.description} Pilih rentang waktu di atas setiap grafik untuk melihat tren jangka pendek atau panjang.`}
        color={sectors.ekonomi.color}
        links={[
          ...(latestMonth ? [{ href: "#inflasi-bulanan", label: "Inflasi bulanan" }] : []),
          { href: "#inflasi", label: "Inflasi tahunan" },
          { href: "#pdb", label: "Produk domestik bruto" },
          { href: "#kurs", label: "Kurs rupiah" },
        ]}
      />

      <div className="mt-12 space-y-16">
        {latestMonth && latestMonth.mtm !== null && (
          <IndicatorSection
            id="inflasi-bulanan"
            title="Inflasi bulanan"
            description="Perubahan harga setiap bulan menurut BPS, terbit di awal bulan berikutnya. Angka di bawah nol berarti harga rata-rata turun."
            sources={["BPS"]}
            stat={{
              value: formatPercent(latestMonth.mtm),
              caption: `${formatDate(latestMonth.date, "MMMM yyyy")}, dari bulan sebelumnya`,
            }}
            news={newsInflation}
          >
            <MonthlyInflationDashboard data={monthlyInflation} />
          </IndicatorSection>
        )}

        <IndicatorSection
          id="inflasi"
          title="Inflasi tahunan"
          description="Kenaikan rata-rata harga barang dan jasa yang dibeli rumah tangga, dibanding tahun sebelumnya."
          sources={unique(rawInflation.map((item) => item.source))}
          stat={
            latestInflation && {
              value: formatPercent(latestInflation.value),
              caption: `Inflasi ${formatDate(latestInflation.date, "yyyy")}`,
            }
          }
          news={newsInflation}
        >
          <InflationDashboard data={inflationData} />
        </IndicatorSection>

        <IndicatorSection
          id="pdb"
          title="Produk domestik bruto"
          description="Nilai semua barang dan jasa yang dihasilkan Indonesia dalam setahun, beserta pertumbuhan riilnya setelah memperhitungkan inflasi."
          sources={unique(rawGDP.map((item) => item.source))}
          stat={
            latestGrowth && latestGrowth.growth !== null
              ? {
                  value: formatPercent(latestGrowth.growth),
                  caption: `Pertumbuhan ekonomi ${formatDate(latestGrowth.date, "yyyy")}`,
                }
              : undefined
          }
          news={newsGDP}
        >
          <GDPDashboard data={gdpData} />
        </IndicatorSection>

        <IndicatorSection
          id="kurs"
          title="Kurs rupiah terhadap dolar AS"
          description="Harga satu dolar AS dalam rupiah. Kurs beli dan jual adalah perkiraan dengan selisih 1,5% dari kurs tengah, bukan kurs resmi bank."
          sources={unique(rates.sources)}
          stat={
            latestRate && {
              value: formatRupiah(latestRate.rate),
              caption: `Kurs tengah, ${formatDate(latestRate.date)}`,
            }
          }
          news={newsExchange}
        >
          <ExchangeDashboard data={rateData} />
        </IndicatorSection>
      </div>
    </div>
  );
}
