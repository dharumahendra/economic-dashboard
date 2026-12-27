import type { CSSProperties, ReactNode } from "react";
import Link from "next/link";
import { sectors, upcomingSectors } from "@/lib/sectors";
import { educationLabel } from "@/lib/education";
import { formatDate, formatPercent, formatRupiah } from "@/lib/format";

export type HomeFigures = {
  rate: { value: number; date: string } | null;
  inflation: { value: number; year: number } | null;
  growth: { value: number; year: number } | null;
  unemployment: { value: number; category: string } | null;
  spans: {
    inflation: string | null;
    gdp: string | null;
    rate: string | null;
    unemployment: string | null;
  };
};

const lineDelay = (index: number) => ({ "--line": index }) as CSSProperties;

export default function HomePage({ figures }: { figures: HomeFigures }) {
  const lines = sentenceLines(figures);

  return (
    <>
      <section className="mx-auto max-w-6xl px-4 pb-16 pt-14 sm:px-6 sm:pb-24 sm:pt-24">
        <h1 className="sr-only">Indonesia360: statistik publik Indonesia</h1>
        {lines.length > 0 ? (
          <p className="max-w-5xl text-[clamp(1.75rem,4.4vw,3.5rem)] font-medium leading-[1.15] tracking-[-0.02em] text-ink-soft">
            {lines.map((line, index) => (
              <span key={index} className="rise-in block text-balance" style={lineDelay(index)}>
                {line}
              </span>
            ))}
          </p>
        ) : (
          <p className="text-2xl font-medium text-ink-soft">
            Data sedang diperbarui. Buka lagi beberapa saat lagi.
          </p>
        )}
        {figures.rate && (
          <p className="rise-in mt-8 max-w-xl text-ink-soft" style={lineDelay(lines.length)}>
            Kurs tengah per {formatDate(figures.rate.date)}. Klik angka mana pun untuk
            melihat grafik lengkapnya.
          </p>
        )}
      </section>

      <section aria-labelledby="topik-judul" className="border-t border-rule">
        <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
          <h2 id="topik-judul" className="text-2xl font-bold">
            Topik yang bisa dijelajahi
          </h2>
          <div className="mt-8 grid gap-6 md:grid-cols-2">
            <SectorBlock
              sector={sectors.ekonomi}
              indicators={[
                { label: "Inflasi tahunan", span: figures.spans.inflation, href: "/economic#inflasi" },
                { label: "Produk domestik bruto", span: figures.spans.gdp, href: "/economic#pdb" },
                { label: "Kurs rupiah terhadap dolar AS", span: figures.spans.rate, href: "/economic#kurs" },
              ]}
            />
            <SectorBlock
              sector={sectors.sosial}
              indicators={[
                {
                  label: "Pengangguran terbuka menurut pendidikan",
                  span: figures.spans.unemployment,
                  href: "/social#pengangguran",
                },
              ]}
            />
          </div>

          <h3 className="mt-16 text-lg font-bold">Sedang disiapkan</h3>
          <ul className="mt-4 grid gap-x-10 gap-y-6 sm:grid-cols-2 lg:grid-cols-3">
            {upcomingSectors.map((sector) => (
              <li key={sector.name}>
                <p className="font-medium text-ink">{sector.name}</p>
                <p className="mt-1 text-sm text-ink-soft">{sector.description}</p>
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section id="tentang" aria-labelledby="tentang-judul" className="scroll-mt-16 border-t border-rule">
        <div className="mx-auto grid max-w-6xl gap-6 px-4 py-16 sm:px-6 md:grid-cols-[1fr_2fr]">
          <h2 id="tentang-judul" className="text-2xl font-bold">
            Tentang data
          </h2>
          <div className="max-w-prose space-y-4 text-ink-soft">
            <p>
              Data publik Indonesia sering tersebar di tabel dan dokumen yang sulit dibaca.
              Indonesia360 mengambil angkanya dari sumber resmi lalu menampilkannya sebagai
              grafik, tanpa tafsiran tambahan.
            </p>
            <p>
              Inflasi tahunan dan pertumbuhan ekonomi berasal dari World Bank. Inflasi bulanan
              dan pengangguran menurut pendidikan berasal dari BPS. Kurs rupiah berasal dari Frankfurter (data Bank
              Sentral Eropa) dan ExchangeRate-API. Beberapa angka 2025 diisi manual dari Bank
              Indonesia, BPS, dan IMF sampai sumber utamanya terbit; sumber setiap angka
              tertulis di bawah judul grafiknya.
            </p>
            <p>
              <Link href="/pipeline" className="font-medium text-ink underline underline-offset-4">
                Lihat kapan setiap data terakhir diperbarui
              </Link>
            </p>
          </div>
        </div>
      </section>
    </>
  );
}

function sentenceLines({ rate, inflation, growth, unemployment }: HomeFigures) {
  const ekonomi = sectors.ekonomi.color;
  const lines: ReactNode[] = [];

  if (rate) {
    lines.push(
      <>
        Satu dolar AS setara{" "}
        <Figure href="/economic#kurs" color={ekonomi}>
          {formatRupiah(rate.value)}
        </Figure>
        .
      </>,
    );
  }
  if (inflation) {
    lines.push(
      <>
        Harga-harga naik{" "}
        <Figure href="/economic#inflasi" color={ekonomi}>
          {formatPercent(inflation.value)}
        </Figure>{" "}
        pada {inflation.year}.
      </>,
    );
  }
  if (growth) {
    lines.push(
      <>
        Ekonomi tumbuh{" "}
        <Figure href="/economic#pdb" color={ekonomi}>
          {formatPercent(growth.value)}
        </Figure>
        {growth.year === inflation?.year ? " di tahun yang sama" : ` pada ${growth.year}`}.
      </>,
    );
  }
  if (unemployment) {
    lines.push(
      <>
        Pengangguran lulusan {educationLabel(unemployment.category)}{" "}
        <Figure href="/social#pengangguran" color={sectors.sosial.color}>
          {formatPercent(unemployment.value)}
        </Figure>
        , tertinggi dari semua jenjang.
      </>,
    );
  }

  return lines;
}

// The number stays in ink; the underline in the sector color says where it leads.
function Figure({ href, color, children }: { href: string; color: string; children: ReactNode }) {
  return (
    <Link
      href={href}
      className="font-extrabold text-ink underline decoration-[length:0.08em] underline-offset-[0.14em] hover:decoration-[length:0.16em]"
      style={{ textDecorationColor: color }}
    >
      {children}
    </Link>
  );
}

type SectorBlockProps = {
  sector: { name: string; href: string; color: string; description: string };
  indicators: Array<{ label: string; span: string | null; href: string }>;
};

function SectorBlock({ sector, indicators }: SectorBlockProps) {
  return (
    <article className="flex flex-col border-t-4 bg-surface p-6" style={{ borderTopColor: sector.color }}>
      <h3 className="text-2xl font-bold">{sector.name}</h3>
      <p className="mt-2 text-ink-soft">{sector.description}</p>
      <ul className="mt-6 divide-y divide-rule border-y border-rule">
        {indicators.map((indicator) => (
          <li key={indicator.href}>
            <Link
              href={indicator.href}
              className="flex items-baseline justify-between gap-4 py-3 font-medium text-ink hover:underline"
            >
              {indicator.label}
              {indicator.span && (
                <span className="whitespace-nowrap text-sm font-normal text-ink-soft tabular-nums">
                  {indicator.span}
                </span>
              )}
            </Link>
          </li>
        ))}
      </ul>
      <Link
        href={sector.href}
        className="mt-6 self-start font-bold text-ink underline decoration-2 underline-offset-4"
      >
        Buka dasbor {sector.name.toLowerCase()}
      </Link>
    </article>
  );
}
