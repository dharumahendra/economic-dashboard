import type { ReactNode } from "react";
import { PageHeader } from "@/components/PageHeader";
import { RevisionExplorer } from "@/components/pipeline/RevisionExplorer";
import { StatusMark } from "@/components/pipeline/StatusMark";
import { StatusTable } from "@/components/pipeline/StatusTable";
import { datasetName, getPipelineStatus } from "@/lib/pipeline";
import { getRevisions } from "@/lib/revisions";
import { palette } from "@/lib/theme";
import { formatDate, formatNumber } from "@/lib/format";

type Status = NonNullable<Awaited<ReturnType<typeof getPipelineStatus>>>;
type Run = Status["latest"];

// The project keeps the database under half of Neon's free 1 GB (docs/PLAN.md, NFR-14).
const DATABASE_LIMIT_MB = 500;

const CHECK_NAMES: Record<string, string> = {
  fetch: "Pengambilan data",
  schema: "Bentuk data",
  catalog: "Katalog seri",
  range: "Rentang wajar",
  completeness: "Kelengkapan",
  spike: "Lonjakan nilai",
  freshness: "Kesegaran",
  step: "Langkah pipeline",
};

export async function PipelinePage() {
  const [status, revisions] = await Promise.all([getPipelineStatus(), getRevisions()]);

  return (
    <div className="mx-auto max-w-6xl px-4 pb-24 pt-12 sm:px-6">
      <PageHeader
        title="Status data"
        description="Setiap malam sebuah pipeline mengambil angka terbaru dari sumber resmi, memeriksanya, lalu memperbarui situs ini. Halaman ini menunjukkan hasilnya."
        color={palette.ink}
        links={[
          ...(status
            ? [
                { href: "#kesegaran", label: "Kesegaran data" },
                { href: "#pemeriksaan", label: "Hasil pemeriksaan" },
                { href: "#riwayat", label: "Riwayat proses" },
              ]
            : []),
          ...(revisions.length > 0 ? [{ href: "#revisi", label: "Riwayat revisi" }] : []),
        ]}
      />

      {status ? (
        <StatusSections status={status} />
      ) : (
        <p className="mt-12 text-lg text-ink-soft">
          Belum ada proses yang tercatat. Statusnya muncul setelah pipeline berjalan berikutnya.
        </p>
      )}

      {revisions.length > 0 && (
        <Section
          id="revisi"
          title="Riwayat revisi"
          description="Angka resmi sering dihitung ulang setelah terbit. Setiap versinya disimpan di sini. Periode yang pertama ditampilkan adalah yang angkanya paling banyak berubah."
        >
          <RevisionExplorer series={revisions} />
          <p className="max-w-prose text-sm text-ink-soft">
            Versi lama berasal dari arsip World Bank, jadi tanggalnya perkiraan. Perubahan yang
            tidak terlihat setelah pembulatan tidak dihitung.
          </p>
        </Section>
      )}
    </div>
  );
}

function StatusSections({ status }: { status: Status }) {
  const { latest, runs, datasets, findings, overdue, databaseBytes } = status;

  return (
    <>
      <dl className="mt-12 grid gap-x-8 gap-y-6 border-y border-rule py-6 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Proses terakhir" note={formatTime(latest.finishedAt)}>
          {overdue ? (
            <StatusMark health="warning" label="Terlambat" />
          ) : (
            <RunStatus run={latest} />
          )}
        </Stat>
        <Stat label="Angka baru" note="ditambahkan di proses terakhir">
          {formatNumber(latest.inserted)}
        </Stat>
        <Stat label="Angka direvisi" note="versi lamanya tetap disimpan">
          {formatNumber(latest.revised)}
        </Stat>
        <Stat label="Ukuran database" note={`dari batas ${DATABASE_LIMIT_MB} MB`}>
          {formatNumber(databaseBytes / 1024 ** 2)} MB
        </Stat>
      </dl>

      <Section
        id="kesegaran"
        title="Kesegaran data"
        description="Periode terbaru yang tersedia dari setiap sumber. Data ditandai terlambat bila melewati jadwal terbit biasanya."
      >
        <StatusTable
          caption="Kesegaran data per sumber"
          columns={[
            { label: "Data" },
            { label: "Status" },
            { label: "Sumber" },
            { label: "Tersedia sampai" },
            { label: "Terakhir berubah" },
          ]}
          rows={datasets.map((dataset) => ({
            key: dataset.name,
            cells: [
              dataset.name,
              <StatusMark key="status" health={dataset.health} label={dataset.label} />,
              dataset.source,
              formatDate(dataset.newestPeriod, "d MMM yyyy"),
              formatDate(dataset.lastChange, "d MMM yyyy"),
            ],
          }))}
        />
      </Section>

      <Section
        id="pemeriksaan"
        title="Hasil pemeriksaan"
        description="Bentuk, rentang nilai, dan kelengkapan diperiksa sebelum angka dipakai. Data yang gagal tidak menggantikan data lama."
      >
        {findings.length === 0 ? (
          <p>
            <StatusMark health="ok" label="Tidak ada masalah di proses terakhir" />
          </p>
        ) : (
          <StatusTable
            caption="Temuan pemeriksaan di proses terakhir"
            columns={[
              { label: "Pemeriksaan" },
              { label: "Tingkat" },
              { label: "Data" },
              { label: "Rincian" },
            ]}
            rows={findings.map((finding) => ({
              key: String(finding.position),
              cells: [
                CHECK_NAMES[finding.check] ?? finding.check,
                finding.level === "error" ? (
                  <StatusMark key="level" health="error" label="Gagal" />
                ) : (
                  <StatusMark key="level" health="warning" label="Peringatan" />
                ),
                datasetName(finding.source),
                <span key="detail" lang="en" className="break-words text-ink-soft">
                  {finding.detail}
                </span>,
              ],
            }))}
          />
        )}
      </Section>

      <Section
        id="riwayat"
        title="Riwayat proses"
        description={`${runs.length} proses terakhir, terbaru di atas.`}
      >
        <StatusTable
          caption="Riwayat proses pipeline"
          columns={[
            { label: "Mulai" },
            { label: "Status" },
            { label: "Lama", numeric: true },
            { label: "Angka baru", numeric: true },
            { label: "Direvisi", numeric: true },
          ]}
          rows={runs.map((run) => ({
            key: run.id,
            cells: [
              formatTime(run.startedAt),
              <RunStatus key="status" run={run} />,
              formatDuration(run.finishedAt.getTime() - run.startedAt.getTime()),
              formatNumber(run.inserted),
              formatNumber(run.revised),
            ],
          }))}
        />
      </Section>
    </>
  );
}

function RunStatus({ run }: { run: Run }) {
  return run.status === "success" ? (
    <StatusMark health="ok" label="Berhasil" />
  ) : (
    <StatusMark health="error" label="Ada yang gagal" />
  );
}

type SectionProps = { id: string; title: string; description: string; children: ReactNode };

function Section({ id, title, description, children }: SectionProps) {
  const headingId = `${id}-judul`;
  return (
    <section id={id} aria-labelledby={headingId} className="mt-16 scroll-mt-20">
      <h2 id={headingId} className="text-2xl font-bold">
        {title}
      </h2>
      <p className="mt-2 max-w-prose text-ink-soft">{description}</p>
      <div className="mt-6 space-y-4">{children}</div>
    </section>
  );
}

function Stat({ label, note, children }: { label: string; note: string; children: ReactNode }) {
  return (
    <div>
      <dt className="text-sm text-ink-soft">{label}</dt>
      <dd>
        <span className="mt-1 block text-2xl font-bold">{children}</span>
        <span className="mt-1 block text-sm text-ink-soft">{note}</span>
      </dd>
    </div>
  );
}

function formatTime(date: Date) {
  return `${formatDate(date, "d MMM yyyy, HH.mm")} WIB`;
}

function formatDuration(milliseconds: number) {
  const seconds = Math.round(milliseconds / 1000);
  return `${Math.floor(seconds / 60)} mnt ${seconds % 60} dtk`;
}
