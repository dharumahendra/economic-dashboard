import { prisma } from "@/lib/prisma";
import { getLatestNews } from "@/services/news/news-service";
import { UnemploymentDashboard } from "@/components/unemployment/UnemployementDashboard";
import { IndicatorSection } from "@/components/IndicatorSection";
import { PageHeader } from "@/components/PageHeader";
import { sectors } from "@/lib/sectors";
import { educationLabel } from "@/lib/education";
import { formatPercent } from "@/lib/format";
import { unique } from "@/lib/utils";

export async function SocialPage() {
  const [rawUnemployment, newsUnemployment] = await Promise.all([
    prisma.unemploymentData.findMany({ orderBy: { year: "asc" } }),
    getLatestNews("unemployment"),
  ]);

  const unemploymentData = rawUnemployment.map(({ year, category, percentage }) => ({
    year,
    category,
    value: percentage,
  }));

  const latestYear = rawUnemployment.at(-1)?.year;
  const highest = rawUnemployment
    .filter((item) => item.year === latestYear)
    .sort((a, b) => b.percentage - a.percentage)[0];

  return (
    <div className="mx-auto max-w-6xl px-4 pb-24 pt-12 sm:px-6">
      <PageHeader
        title={sectors.sosial.name}
        description={`${sectors.sosial.description} Pilih jenjang pendidikan untuk membandingkannya dengan jenjang lain.`}
        color={sectors.sosial.color}
      />

      <div className="mt-12">
        <IndicatorSection
          id="pengangguran"
          title="Tingkat pengangguran terbuka"
          description="Persentase angkatan kerja yang belum mendapat pekerjaan, dikelompokkan menurut pendidikan terakhir."
          sources={unique(rawUnemployment.map((item) => item.source))}
          stat={
            highest && {
              value: formatPercent(highest.percentage),
              caption: `Lulusan ${educationLabel(highest.category)}, tertinggi pada ${highest.year}`,
            }
          }
          news={newsUnemployment}
        >
          <UnemploymentDashboard data={unemploymentData} />
        </IndicatorSection>
      </div>
    </div>
  );
}
