# Indonesia360: Rencana & Pedoman Development (v0.2)

> Dokumen ini adalah **pedoman development**. Setiap pekerjaan mengikuti urutan sub-proyek di §9 dan
> aturan di §5–§8. Latar belakang ide dan referensi riset ada di [`IDEAS-ML-DE.md`](IDEAS-ML-DE.md).
> Dasar teori (rumus, asumsi, hitungan yang diimplementasikan sendiri) ada di [`TEORI.md`](TEORI.md)
> dan wajib dirujuk setiap SP dan model card.
>
> Status: ✅ sudah ada · 🟡 ada tapi belum lengkap · ⬜ rencana. Bagian bertanda **[REVIEW]** masih
> menunggu keputusan (lihat §11).
>
> Riwayat: v0.1 (12 Des 2026) spesifikasi dasbor · **v0.2 (12 Des 2026)** ditambah arsitektur hybrid
> Python + Rust, pipeline data, protokol ML, dan roadmap sub-proyek. 14 Des 2026: OD-1 & OD-2
> diputuskan; situs dipindah ke `web/`; `TEORI.md` ditambahkan.

---

## Daftar Isi

1. [Ringkasan Produk](#1-ringkasan-produk)
2. [Fitur](#2-fitur)
3. [Kebutuhan Fungsional & Non-Fungsional](#3-kebutuhan-fungsional--non-fungsional)
4. [Use Case & User Flow](#4-use-case--user-flow)
5. [Arsitektur Target (Hybrid)](#5-arsitektur-target-hybrid)
6. [Arsitektur Data](#6-arsitektur-data)
7. [Protokol ML](#7-protokol-ml)
8. [Lingkungan Kerja, CI/CD & Konvensi](#8-lingkungan-kerja-cicd--konvensi)
9. [Roadmap Sub-Proyek](#9-roadmap-sub-proyek)
10. [Keputusan Arsitektur (ADR)](#10-keputusan-arsitektur-adr)
11. [Keputusan Terbuka](#11-keputusan-terbuka-review)
12. [Risiko](#12-risiko)
13. [Backlog Teknis](#13-backlog-teknis)

---

## 1. Ringkasan Produk

**Indonesia360** adalah dasbor web publik yang menampilkan statistik resmi Indonesia sebagai grafik
yang mudah dibaca. Proyek ini sekaligus **portfolio ML engineer & data engineer**: datanya dikumpulkan
lewat pipeline sendiri, dan modelnya **dilatih sendiri** (bukan memanggil API AI), dievaluasi secara
jujur, lalu prediksinya dicatat dan dinilai secara publik.

| Item | Isi |
|---|---|
| Target pengguna | Masyarakat umum, pelajar/mahasiswa, jurnalis, peneliti, perekrut teknis |
| Bahasa UI | Indonesia |
| Akses | Publik, tanpa login |
| Sektor aktif | Ekonomi, Sosial |
| Sektor rencana | Pendidikan, Kesehatan, Pariwisata, Prasarana, Lingkungan, Energi |
| Batasan biaya | **Rp 0**. Semua layanan memakai paket gratis (ADR-02) |

### Tech stack

| Lapisan | Teknologi | Status |
|---|---|---|
| Web | Next.js 16 (App Router, Turbopack), React 19, TypeScript 5.9, Tailwind CSS 4, Recharts 3 | ✅ |
| DB serving | PostgreSQL (Neon Free) via Prisma 5 | ✅ |
| Pipeline data | Python 3.12, uv, Polars, DuckDB, Parquet, dbt-core + dbt-duckdb, Dagster OSS, pandera | ⬜ |
| ML training | scikit-learn, LightGBM, statsmodels, MAPIE, PyTorch, Transformers (IndoBERT), PyTorch Geometric, MLflow | ⬜ |
| ML serving | Rust: `ort` (ONNX Runtime), `tract` + `wasm-bindgen` (browser) | ⬜ |
| Penyimpanan lake & model | Hugging Face Hub (dataset privat + model) | ⬜ |
| GPU | Kaggle Notebooks (cadangan: Colab) | ⬜ |
| Otomasi | GitHub Actions | ⬜ |
| Hosting web | Vercel Hobby | ⬜ **[REVIEW]** belum di-deploy |

---

## 2. Fitur

### 2.1 Beranda (`/`)
| # | Fitur | Status |
|---|---|---|
| F-01 | Kalimat ringkasan dengan angka terbaru: kurs USD/IDR, inflasi, pertumbuhan ekonomi, pengangguran tertinggi per jenjang | ✅ |
| F-02 | Setiap angka menautkan ke grafik lengkapnya | ✅ |
| F-03 | Kartu sektor berisi indikator + rentang tahun data | ✅ |
| F-04 | Daftar sektor "Sedang disiapkan" | ✅ |
| F-05 | Bagian "Tentang data" | ✅ |
| F-06 | Fallback "Data sedang diperbarui" bila DB kosong | ✅ |
| F-07 | Kalimat nowcast: "Perkiraan inflasi bulan ini: x% (rentang a–b%)" | ⬜ SP-5 |

### 2.2 Dasbor Ekonomi (`/economic`)
| # | Fitur | Status |
|---|---|---|
| F-10 | Inflasi tahunan + filter rentang | ✅ |
| F-11 | PDB nominal + pertumbuhan riil, tooltip tersinkron | ✅ |
| F-12 | Kurs USD/IDR + filter 1 bln–semua | ✅ |
| F-13 | Kartu angka terbaru per indikator | ✅ |
| F-14 | Tabel data alternatif di bawah setiap grafik | ✅ |
| F-15 | Atribusi sumber | ✅ |
| F-16 | Berita terkait 7 hari terakhir | ✅ |
| F-17 | Navigasi lompat ke bagian | ✅ |
| F-18 | Inflasi **bulanan** (BPS) menggantikan/melengkapi inflasi tahunan World Bank | ✅ |
| F-19 | **Rupiah Stress Radar**: rezim kurs + fan chart forecast 1–30 hari + peluang melewati ambang | ⬜ SP-3 |
| F-20a | **Inflasi Hari Ini**: nowcast bulan berjalan per kota + kelompok makanan | ⬜ SP-5 |
| F-20b | **Hawk-o-meter**: skor nada siaran pers BI + probabilitas keputusan RDG berikutnya | ⬜ SP-6 |
| F-20c | **Indeks sentimen berita ekonomi** harian | ⬜ SP-7 |
| F-20d | **Simulator kebijakan** interaktif (berjalan di browser) | ⬜ SP-9 |
| F-20e | **Riwayat revisi**: grafik versi-versi angka yang pernah dirilis untuk satu periode (di `/pipeline`) | ✅ |

### 2.3 Dasbor Sosial (`/social`)
| # | Fitur | Status |
|---|---|---|
| F-21 | Pengangguran terbuka menurut pendidikan | ✅ |
| F-22 | Pilih jenjang yang disorot | ✅ |
| F-23 | Filter rentang | ✅ |
| F-24 | Kartu pengangguran tertinggi | ✅ |
| F-25 | Tabel data + berita | ✅ |
| F-26 | **Paradoks SMK**: indeks ketidakcocokan skill lowongan vs jurusan | ⬜ SP-10 |

### 2.4 Halaman baru
| # | Halaman | Isi | Status |
|---|---|---|---|
| F-30 | `/pangan` | **Peta Rambatan Harga** pangan antar kota + prediksi 7–14 hari | ⬜ SP-8 |
| F-31 | `/models` | **Leaderboard Prediction Ledger**: setiap model vs baseline, skor historis, model card | ⬜ SP-2 |
| F-32 | `/pipeline` | Status pipeline: kesegaran tiap sumber, run terakhir, jumlah baris, hasil uji kualitas | ✅ |

### 2.5 Pipeline & ML (backend)
| # | Fitur | Status |
|---|---|---|
| F-40 | ~~Endpoint `GET/POST /api/cron/update` (TypeScript)~~ | ✅ dihapus 29 Des 2026, digantikan pipeline Python |
| F-41 | ~~Script `pnpm update:bps`~~ | ✅ dihapus 29 Des 2026, digantikan pipeline Python |
| F-42 | Seed histori kurs Frankfurter (`pnpm db:seed`) | ✅ hanya untuk database baru; backfill pipeline membaca histori ini |
| F-43 | Cache kurs 1 jam + pengurangan resolusi titik data | ✅ |
| F-44 | Data lake bitemporal (Bronze/Silver/Gold) | ✅ |
| F-45 | Pipeline harian terjadwal di GitHub Actions | ✅ |
| F-46 | Framework backtest + baseline + MLflow | ⬜ SP-2 |
| F-47 | Prediction Ledger append-only + hash chain | ⬜ SP-2 |
| F-48 | Service inferensi Rust (ONNX) | ⬜ SP-4 |

---

## 3. Kebutuhan Fungsional & Non-Fungsional

### 3.1 Functional Requirements

| ID | Kebutuhan | Fitur |
|---|---|---|
| FR-01 | Beranda menampilkan nilai terbaru kurs, inflasi, pertumbuhan ekonomi, dan pengangguran tertinggi. | F-01 |
| FR-02 | Setiap angka di beranda menautkan ke grafiknya. | F-02 |
| FR-03 | Sistem menampilkan grafik deret waktu untuk setiap indikator aktif. | F-10–F-12, F-21 |
| FR-04 | Filter rentang waktu dihitung dari titik data terbaru. | F-10, F-12, F-23 |
| FR-05 | Pengguna dapat memilih jenjang pendidikan yang disorot. | F-22 |
| FR-06 | Setiap grafik punya tabel data alternatif. | F-14, F-25 |
| FR-07 | Setiap indikator dan prediksi menampilkan sumber datanya / versi modelnya. | F-15, F-31 |
| FR-08 | Berita terkait tampil maks. 8 per topik; gagal → pesan kosong. | F-16 |
| FR-09 | Pipeline mengambil data setiap hari dan **tidak pernah menimpa** versi lama; setiap perubahan nilai disimpan sebagai versi baru. | F-44, F-45 |
| FR-10 | Sistem dapat menjawab "nilai seri X untuk periode P **menurut pengetahuan pada tanggal T**". | F-44 |
| FR-11 | Endpoint/aksi tulis wajib terautentikasi (Bearer token atau secret GitHub Actions). | F-40, F-45 |
| FR-12 | Angka manual sementara disimpan sebagai sumber `manual` yang otomatis kalah oleh rilis resmi. | F-44 |
| FR-13 | Setiap prediksi yang tampil di situs **sudah tercatat di Ledger sebelum** angka resminya rilis. | F-47 |
| FR-14 | Setelah angka resmi rilis, prediksi dinilai otomatis dan skornya tampil di `/models`. | F-31, F-47 |
| FR-15 | Setiap prediksi menampilkan interval ketidakpastian, bukan hanya satu angka. | F-19, F-20a |
| FR-16 | Setiap model punya model card: data, periode latih, baseline, metrik backtest, keterbatasan. | F-31 |
| FR-17 | `/pipeline` menampilkan kesegaran setiap sumber dan hasil uji kualitas run terakhir. | F-32 |
| FR-18 | Prediksi finansial (kurs, BI-Rate) menampilkan disclaimer "bukan saran investasi". | F-19, F-20b |

### 3.2 Non-Functional Requirements

| ID | Kategori | Kebutuhan | Target |
|---|---|---|---|
| NFR-01 | Performa | Waktu render halaman | ≤ 3 dtk muat pertama; ≤ 1 dtk dengan cache |
| NFR-02 | Performa | Data yang dikirim ke browser per grafik | ≤ 1.000 titik |
| NFR-03 | Ketersediaan | Sumber eksternal gagal tidak membuat halaman error | Fallback kosong + log |
| NFR-04 | Ketersediaan | DB serverless "tidur" tidak menyebabkan error | `connect_timeout=15` ✅ |
| NFR-05 | Keamanan | Secret hanya di `.env` lokal & GitHub Secrets; tidak pernah di git | ✅ `.env*` di-ignore |
| NFR-06 | Keamanan | Web memakai role DB **read-only**; pipeline memakai role tulis terpisah; role pipeline tidak punya `UPDATE/DELETE` pada tabel Ledger | SP-0 / SP-2 |
| NFR-07 | Aksesibilitas | WCAG 2.1 AA; grafik baru wajib punya tabel alternatif & teks pembaca layar | Audit tiap fitur baru |
| NFR-08 | Responsif | Layout ≥ 360 px | ✅ |
| NFR-09 | Akurasi | Setiap angka dapat ditelusuri ke file Bronze asalnya | `raw_ref` di Silver |
| NFR-10 | Maintainability | `tsc`, ESLint, ruff, pytest, `cargo clippy`, `cargo test` lulus di CI | SP-0 |
| NFR-11 | Reproducibility | Setiap run training mencatat commit git, `uv.lock`, revisi dataset HF, seed, dan hyperparameter | SP-2 |
| NFR-12 | Validitas ML | Backtest hanya memakai fitur `as_of` (bebas look-ahead bias) | SP-2 |
| NFR-13 | Kalibrasi | Cakupan interval 80% di backtest berada di 75–85% | Syarat promosi model |
| NFR-14 | Biaya | Rp 0. Neon ≤ 500 MB (separuh kuota 1 GB); pipeline harian ≤ 20 menit; GPU Kaggle ≤ 30 jam/minggu | Dipantau di `/pipeline` |
| NFR-15 | Kesegaran | Data harian ≤ 36 jam; data bulanan ≤ 3 hari setelah rilis resmi | Uji freshness |
| NFR-16 | Lokalisasi | Format Rp, %, tanggal & WIB | ✅ |
| NFR-17 | Parity | Output inferensi Rust = output Python (selisih ≤ 1e-6 relatif) pada data uji yang sama | SP-4 |

---

## 4. Use Case & User Flow

### 4.1 Aktor

| Aktor | Deskripsi |
|---|---|
| Pengunjung | Membuka situs, tanpa login |
| Admin (kamu) | Menjalankan pipeline/training manual, melabeli data, mempromosikan model |
| Scheduler | GitHub Actions terjadwal |
| Sumber eksternal | World Bank, BPS, Bank Indonesia (PIHPS, BI-Rate, JISDOR, siaran pers), ExchangeRate-API, Frankfurter, Google News |
| Kaggle | Tempat training GPU |

### 4.2 Use case

```mermaid
flowchart LR
  P((Pengunjung))
  A((Admin))
  C((Scheduler))

  P --- UC1[UC-01 Lihat ringkasan beranda]
  P --- UC2[UC-02 Lihat dasbor sektor]
  P --- UC3[UC-03 Filter / pilih jenjang]
  P --- UC4[UC-04 Lihat prediksi + interval]
  P --- UC5[UC-05 Cek rekam jejak model]
  P --- UC6[UC-06 Cek status pipeline]
  P --- UC7[UC-07 Coba simulator kebijakan]
  A --- UC8[UC-08 Backfill / jalankan pipeline manual]
  A --- UC9[UC-09 Latih & evaluasi model]
  A --- UC10[UC-10 Labeli data teks]
  A --- UC11[UC-11 Promosikan model ke produksi]
  C --- UC12[UC-12 Pipeline harian]
  C --- UC13[UC-13 Nilai prediksi yang jatuh tempo]
```

| ID | Use case | Aktor | Alur utama | Alur alternatif |
|---|---|---|---|---|
| UC-01 | Lihat ringkasan | Pengunjung | Buka `/` → angka terbaru + nowcast | DB kosong → pesan fallback |
| UC-02 | Lihat dasbor sektor | Pengunjung | Buka `/economic`, `/social`, `/pangan` | Berita gagal → pesan kosong |
| UC-03 | Filter / pilih | Pengunjung | Klik tombol → grafik & tabel berubah di klien | — |
| UC-04 | Lihat prediksi | Pengunjung | Lihat fan chart / angka + interval + versi model | Model belum lolos promosi → tampil baseline + label "baseline" |
| UC-05 | Rekam jejak | Pengunjung | Buka `/models` → skor tiap model vs baseline | Belum ada prediksi jatuh tempo → "menunggu rilis" |
| UC-06 | Status pipeline | Pengunjung | Buka `/pipeline` | Sumber basi → tanda peringatan |
| UC-07 | Simulator | Pengunjung | Geser parameter → model ONNX di browser menghitung ulang | Browser tanpa WebAssembly → tabel hasil pra-hitung |
| UC-08 | Pipeline manual | Admin | `workflow_dispatch` atau `uv run dagster asset materialize ...` | Uji kualitas gagal → run berhenti, Neon tidak di-update |
| UC-09 | Latih model | Admin | Laptop (CPU) atau Kaggle (GPU) → MLflow → model card | Kalah dari baseline → tidak dipromosikan, hasil tetap didokumentasikan |
| UC-10 | Labeli teks | Admin | Label Studio lokal → ekspor ke Bronze | — |
| UC-11 | Promosi model | Admin | Lolos syarat §7.5 → unggah ke HF Hub dengan tag → update `models.yaml` | — |
| UC-12 | Pipeline harian | Scheduler | Ingest → uji → transform → sync lake → ekspor Neon → inferensi → Ledger | Satu sumber gagal → sumber lain tetap jalan, status merah di `/pipeline` |
| UC-13 | Nilai prediksi | Scheduler | Angka resmi baru → cocokkan dengan prediksi → tulis skor | — |

### 4.3 User flow pengunjung

```mermaid
flowchart TD
  S([Buka situs]) --> H[Beranda]
  H -->|Klik angka / nowcast| E[/economic/]
  H -->|Menu| SO[/social/]
  H -->|Menu| PG[/pangan/]
  H -->|Menu| M[/models/]
  E --> R[Pilih rentang] --> G[Grafik & tabel diperbarui]
  E --> FC[Lihat fan chart prediksi] --> M
  E --> SIM[Simulator kebijakan]
  SO --> L[Pilih jenjang] --> G
  PG --> MAP[Peta rambatan harga → pilih komoditas & kota]
  M --> MC[Model card + skor historis]
  M --> PL[/pipeline/]
```

### 4.4 Flow pipeline harian

```mermaid
flowchart TD
  T([GitHub Actions 19.00 WIB]) --> PULL[Tarik lake dari HF Dataset privat]
  PULL --> ING[Ingest tiap sumber → Bronze]
  ING --> QC{Uji kontrak & kualitas}
  QC -->|Gagal| STOP[Tandai sumber merah<br/>jangan ubah Silver]
  QC -->|Lolos| SCD[Merge bitemporal → Silver]
  SCD --> DBT[dbt → Gold]
  DBT --> PUSH[Push lake ke HF]
  DBT --> EXP[Ekspor Gold → Neon]
  EXP --> INF[Inferensi: Rust + ONNX]
  INF --> LED[Tulis prediksi ke Ledger]
  EXP --> SCORE[Nilai prediksi jatuh tempo]
  LED --> HASH[Commit head hash Ledger ke git]
  STOP --> RUN[Catat PipelineRun]
  HASH --> RUN
  SCORE --> RUN
```

---

## 5. Arsitektur Target (Hybrid)

### 5.1 Pembagian bahasa

| Bahasa | Tanggung jawab | Alasan |
|---|---|---|
| **Python** | Ingest, transformasi, uji kualitas, eksplorasi, training, evaluasi, ekspor ONNX | Ekosistem ML & data paling matang; Kaggle berbasis Python |
| **Rust** | Inferensi harian (memuat ONNX, menulis Ledger), modul WebAssembly untuk simulator | Cepat, satu binary, hemat memori; menunjukkan skill production ML |
| **TypeScript** | Situs Next.js: hanya **membaca** Neon | Sudah ada; web tidak boleh melakukan ingest setelah SP-1 |

### 5.2 Diagram komponen

```mermaid
flowchart LR
  subgraph Sumber
    WB[World Bank]
    BPS[BPS WebAPI]
    BI[BI: PIHPS · BI-Rate · JISDOR · siaran pers]
    FX[ExchangeRate-API · Frankfurter]
    GN[Google News RSS]
  end

  subgraph GHA[GitHub Actions - terjadwal]
    PIPE[pipeline/ Python<br/>Dagster + dbt + DuckDB]
    INF[inference/ Rust<br/>ort + ONNX]
  end

  subgraph HF[Hugging Face Hub]
    LAKE[(Dataset privat<br/>Bronze/Silver/Gold Parquet)]
    MODELS[(Model repo<br/>ONNX + model card)]
  end

  subgraph Laptop[Laptop / Kaggle]
    TRAIN[ml/ Python<br/>training + backtest + MLflow]
  end

  NEON[(Neon Postgres<br/>serving + Ledger)]
  WEB[Next.js di Vercel]
  WASM[Modul WASM Rust<br/>di browser]

  Sumber --> PIPE
  PIPE <--> LAKE
  PIPE --> NEON
  LAKE --> TRAIN
  TRAIN --> MODELS
  MODELS --> INF
  LAKE --> INF
  INF --> NEON
  NEON --> WEB
  MODELS --> WASM
  WEB --> WASM
```

### 5.3 Struktur repo (monorepo)

```
economic-dashboard/
├── web/                                        # TypeScript: situs Next.js + Prisma (pnpm)
│   ├── app/ components/ lib/ services/ prisma/ public/ scripts/
│   ├── package.json · pnpm-lock.yaml
│   └── .env                # lokal saja, tidak di-commit
├── pipeline/                                   # Python: data engineering
│   ├── pyproject.toml
│   ├── src/i360_pipeline/
│   │   ├── sources/        # satu modul per sumber: worldbank, bps, pihps, bi_rate, jisdor, fx, news
│   │   ├── lake/           # penyimpanan bitemporal, sinkronisasi HF, query as_of
│   │   ├── contracts/      # skema pandera per sumber
│   │   ├── assets/         # definisi aset Dagster
│   │   ├── serve/          # ekspor Gold → Neon
│   │   └── manual_overrides.yaml
│   ├── dbt/                # proyek dbt (Silver → Gold)
│   └── tests/              # termasuk fixture respons sumber yang direkam
├── ml/                                         # Python: training & evaluasi
│   ├── pyproject.toml
│   ├── src/i360_ml/
│   │   ├── common/         # backtest, metrik, baseline, fitur as_of, ekspor ONNX, klien Ledger
│   │   └── models/         # rupiah_radar, inflation_nowcast, hawkometer, news_sentiment,
│   │                       # price_graph, policy_sim, smk_gap, nightlights
│   ├── notebooks/          # eksplorasi saja, tidak dipakai produksi
│   ├── kaggle/             # metadata kernel per job GPU
│   ├── models.yaml         # registry: model aktif, versi, tag HF
│   └── tests/
├── inference/                                  # Rust
│   ├── Cargo.toml          # workspace
│   └── crates/
│       ├── i360-infer/     # binary inferensi harian
│       └── i360-sim-wasm/  # simulator di browser (SP-9)
├── pyproject.toml          # uv workspace (anggota: pipeline, ml)
├── .github/workflows/      # web-ci, python-ci, rust-ci, daily, train-dispatch
└── docs/                   # PLAN.md, IDEAS-ML-DE.md, TEORI.md, model-cards/
```

---

## 6. Arsitektur Data

### 6.1 Sumber data

| ID | Sumber | Seri | Frekuensi | Cara ambil | Status / catatan |
|---|---|---|---|---|---|
| S-01 | World Bank | Inflasi, PDB nominal, pertumbuhan riil | Tahunan | API JSON | ✅ ada di TS, dipindah ke Python |
| S-02 | ExchangeRate-API | USD/IDR terbaru | Harian | API (key) | ✅ dipindah. Satu seri `fx.usd_idr` (diputuskan 14 Des 2026); nilai yang sudah terkumpul menjadi historinya |
| S-03 | Frankfurter | Histori USD/IDR 2005– | Harian | API | ✅ dipindah. Hanya mengisi tanggal yang tidak ada dari S-02, tanpa mengambil ulang yang sudah ada |
| S-04 | BPS WebAPI | Pengangguran per pendidikan (var 1179) | Tahunan | API (key) | ✅ dipindah |
| S-05 | BPS WebAPI | **IHK/inflasi bulanan per kota & kelompok pengeluaran** | Bulanan | API (key) | ✅ var 1 (m-to-m, sejak 2017), 2245 (IHK 2022=100), 2249 (y-on-y), 2212–2222 & 2250–2260 (11 kelompok), sejak 2024. 150 kota + nasional |
| S-06 | BI PIHPS | Harga pangan per kota & komoditas | Harian | JSON di balik tabel harga bi.go.id/hargapangan, harian dan histori | ✅ pasar tradisional, 21 komoditas, 204 wilayah, sejak 2018. robots.txt mengizinkan; jeda 2 detik. © Bank Indonesia: data harian hanya di lake privat, situs menampilkan agregat dengan keterangan sumber |
| S-07 | BI | Histori BI-Rate + tautan siaran pers | Per RDG | Halaman BI-Rate; histori lewat tombol "Unduh" (Excel) | ✅ `bi.policy_rate`, 131 keputusan sejak 21 Apr 2016. robots.txt mengizinkan; jeda 2 detik |
| S-08 | BI | Teks siaran pers RDG | Per RDG | HTML → teks | ✅ `silver/press_releases`, HTML mentah di Bronze. © Bank Indonesia: teks hanya di lake privat, situs hanya menampilkan skor, kutipan pendek, dan tautan (diputuskan 16 Des 2026) |
| S-09 | BI | JISDOR | Harian | Halaman JISDOR; histori lewat tombol "Unduh" (Excel) | ✅ `fx.jisdor` sejak 20 Mei 2013, terpisah dari `fx.usd_idr` (diputuskan 16 Des 2026) |
| S-10 | Google News | Judul berita per topik | Harian | RSS | 🟡 dipakai tapi belum diarsipkan. Feed hanya mengizinkan pemakaian pribadi non-komersial; tetap dipakai karena proyek non-komersial (diputuskan 14 Des 2026) |
| S-11 | Manual | Angka sementara sebelum rilis resmi | Ad hoc | `manual_overrides.yaml` | 🟡 sekarang hardcode di TS. Tiap angka mencatat dokumen sumber dan tanggal rilis; inflasi BI/BPS (Des ke Des) dan World Bank (rata-rata tahunan) dibedakan |
| S-12 | Google Trends | Minat pencarian | Mingguan | **[REVIEW]** belum ada API gratis yang stabil | ⬜ opsional |
| S-13 | Lowongan kerja | Teks lowongan | Harian | **[REVIEW]** ToS | ⬜ SP-10 |
| S-14 | VIIRS (Earth Engine) | Cahaya malam | Bulanan | Earth Engine | ⬜ SP-11 |

### 6.2 Lapisan lake (Medallion)

| Lapisan | Isi | Format | Aturan |
|---|---|---|---|
| **Bronze** | Respons mentah persis seperti diterima (JSON/XML/HTML/CSV) | File asli, path `bronze/{source}/{yyyy}/{mm}/{dd}/{run_id}-{sha256[:8]}.{ext}` (isi sama → nama sama; isi beda → nama beda, jadi run ulang di hari yang sama tidak bentrok) + `{file}.meta.json` berisi waktu ambil UTC (menjadi `known_from` di Silver) | **Immutable**, tidak pernah diubah/dihapus |
| **Silver** | Observasi bersih, bertipe, **bitemporal** | Parquet, partisi per `source` | Hanya diubah lewat merge SCD2 (§6.3) |
| **Gold** | Mart & fitur siap pakai (agregat, fitur model) | Parquet via dbt | Bisa dibangun ulang kapan pun dari Silver |
| **Serving** | Subset Gold untuk situs + Ledger | Neon Postgres | Anggaran ≤ 500 MB |

Lokasi permanen: **dataset privat Hugging Face** (gratis s.d. 100 GB privat). Setiap run menarik lake,
memprosesnya dengan DuckDB, lalu mendorong perubahan sebagai satu commit (commit hash = ID snapshot
data untuk reproducibility).

### 6.3 Model bitemporal (D-1)

**Tabel Silver `observations`:**

| Kolom | Tipe | Keterangan |
|---|---|---|
| `series_id` | text | Mis. `bps.cpi.yoy.kota.3171`, `pihps.retail.cabai_rawit.kota.3578`, `fx.usd_idr.mid` |
| `period_start`, `period_end` | date | Periode ekonomi yang diukur |
| `value` | double | Nilai |
| `known_from` | timestamptz (UTC) | Sejak kapan versi ini diketahui |
| `known_until` | timestamptz, nullable | Sampai kapan berlaku; `NULL` = versi terkini |
| `known_from_estimated` | bool | `true` untuk backfill histori (tanggal rilis diperkirakan dari kalender rilis) |
| `source` | text | `bps`, `pihps`, `manual`, ... |
| `ingest_run_id` | text | ID run pipeline |
| `raw_ref` | text | Path file Bronze asal |

**Tabel Silver `series`** (katalog): `series_id`, nama, unit, frekuensi, sumber, lisensi, deskripsi.

**Aturan merge (SCD tipe 2):**
1. Ambil versi terkini (`known_until IS NULL`) untuk setiap `(series_id, period_start)` yang masuk.
2. Nilai sama (toleransi 1e-9) → tidak ada perubahan.
3. Nilai berbeda → tutup versi lama (`known_until = now`), sisipkan versi baru (`known_from = now`).
4. Periode baru → sisipkan dengan `known_from = now`.
5. Sumber `manual` → berlaku hanya sampai sumber resmi untuk periode yang sama masuk; setelah itu
   versi manual ditutup otomatis.
6. **Tidak ada `DELETE` dan tidak ada `UPDATE` pada kolom `value`.**

**Query `as_of(t)`:**
```sql
SELECT * FROM observations
WHERE known_from <= :t AND (known_until IS NULL OR known_until > :t)
```

### 6.4 Kontrak & kualitas data

| Uji | Contoh | Bila gagal |
|---|---|---|
| Skema (pandera) | Kolom wajib ada, tipe benar | Sumber ditolak, Bronze tetap disimpan |
| Rentang nilai | Inflasi -10%–100% (seri World Bank s.d. 1.500% karena hiperinflasi 1966), harga > 0; batas per seri di `catalog.py` | Baris dibuang dengan peringatan; gagal bila > 1% baris |
| Duplikat | Unik per `(series_id, period_start, known_from)` | Run gagal |
| Kelengkapan | Jumlah kota/komoditas per hari tidak turun > 20% dari median 30 hari | Peringatan |
| Freshness | Lihat NFR-15 | Status merah di `/pipeline` |
| Lonjakan | Perubahan harian > 5σ | Peringatan, tidak memblokir |

Hasil setiap uji disimpan ke tabel Neon `DataQualityCheck` dan ditampilkan di `/pipeline`.

### 6.5 Skema serving (Neon / Prisma)

| Tabel | Isi | Penulis |
|---|---|---|
| `InflationData`, `GDPData`, `ExchangeRate`, `UnemploymentData` | Versi terkini (dipertahankan agar halaman lama tetap jalan) | Pipeline (sejak SP-1) |
| `Series`, `Observation` | Katalog + nilai terkini seri kecil (bulanan/tahunan) | Pipeline |
| `ObservationRevision` | Riwayat versi untuk seri yang ditampilkan di "Riwayat revisi" | Pipeline |
| `FoodPriceWeekly` | Agregat mingguan PIHPS per provinsi × komoditas (detail harian per kota tetap di lake) | Pipeline |
| `PipelineRun`, `DataQualityCheck` | Status run & uji | Pipeline |
| `ModelVersion` | Model aktif, tag HF, metrik backtest, URL model card | Admin (via pipeline) |
| `Forecast` | Prediksi (Ledger) | Inferensi Rust, **append-only** |
| `ForecastScore` | Skor prediksi setelah angka resmi rilis | Pipeline |
| `CommodityPrice` | Harga pangan nasional harian (PIHPS); kolom lama ternyata sudah cocok (OD-7) | Pipeline |

Role Postgres: `web_reader` (SELECT saja), `pipeline_writer` (tulis semua kecuali UPDATE/DELETE pada
`Forecast`).

### 6.6 Prediction Ledger (D-4)

**Tabel `Forecast`:**

| Kolom | Keterangan |
|---|---|
| `id` | UUID |
| `modelId`, `modelVersion` | Mis. `rupiah_radar`, `2027.01.0` |
| `seriesId` | Seri target |
| `targetPeriodStart` | Periode yang ditebak |
| `horizonDays` | Jarak dari `issuedAt` ke target |
| `issuedAt` | Waktu prediksi dibuat (UTC) |
| `dataSnapshot` | Commit hash dataset HF yang dipakai |
| `point` | Prediksi titik |
| `quantiles` | JSON: q05, q10, q25, q50, q75, q90, q95 (atau probabilitas kelas) |
| `payloadHash` | SHA-256 dari isi baris di atas |
| `prevHash` | `payloadHash` baris sebelumnya (hash chain) |

**`ForecastScore`:** `forecastId`, nilai aktual, `actualKnownAt`, error absolut, pinball loss / log loss,
`coveredP80` (bool), `scoredAt`.

**Aturan:**
- Ditulis hanya oleh inferensi; tidak bisa diubah (role tanpa UPDATE/DELETE).
- Penilaian memakai **rilis pertama** angka resmi (dari tabel bitemporal), bukan versi revisi.
- Setiap hari head hash ditulis ke `ledger/heads/YYYY-MM-DD.txt` dan di-commit oleh workflow, sehingga
  siapa pun bisa memverifikasi bahwa riwayat tidak diubah.

---

## 7. Protokol ML

Berlaku untuk **semua** model. Model yang tidak memenuhi protokol tidak boleh tampil di situs.

### 7.1 Data & fitur
- Fitur dibangun **hanya** lewat `as_of(t)` (§6.3).
- Setiap run mencatat `dataSnapshot` (commit dataset HF).
- Target dinilai terhadap **rilis pertama**.

### 7.2 Skema evaluasi
- **Rolling-origin backtest** (expanding window): latih sampai `t`, prediksi `t+h`, geser `t`.
- Periode uji minimal 24 titik untuk model bulanan, 250 hari untuk model harian; kalau data kurang,
  tulis jujur di model card.
- Tidak ada shuffle, tidak ada K-fold acak untuk data waktu.

### 7.3 Baseline wajib

| Jenis tugas | Baseline |
|---|---|
| Forecast deret waktu | Naive (nilai terakhir), seasonal naive, ARIMA/ETS, **Chronos zero-shot** |
| Klasifikasi keputusan (RDG) | Kelas mayoritas, "sama dengan keputusan sebelumnya", logit dengan 2–3 fitur makro |
| Klasifikasi teks | Kamus kata (hawkish/dovish), TF-IDF + logistic regression |
| Kausal | Pre/post sederhana, tren linear |

### 7.4 Metrik

| Jenis | Metrik utama | Pendukung |
|---|---|---|
| Forecast titik | MAE | RMSE, MAPE (bila tidak ada nol) |
| Forecast distribusi | Pinball loss rata-rata, CRPS | Cakupan interval 80% & 95% |
| Klasifikasi | Log loss | Brier, akurasi, F1 makro, kurva kalibrasi |
| Rezim | Log-likelihood out-of-sample | Durasi rezim, kesesuaian dengan peristiwa yang diketahui |

### 7.5 Syarat promosi ke produksi
1. Mengalahkan baseline terbaik pada metrik utama di backtest (perbedaan dilaporkan dengan interval
   bootstrap atau uji Diebold-Mariano).
2. Cakupan interval 80% berada di 75–85% (NFR-13).
3. Model card lengkap (§7.6).
4. Lolos parity test Rust vs Python (NFR-17).
5. Kalau gagal: **baseline yang tampil**, berlabel "baseline", dan hasil model tetap didokumentasikan.

### 7.6 Model card (`docs/model-cards/{model}.md`)
Tujuan · data & periode latih · fitur · arsitektur & hyperparameter · **dasar teori & asumsi (ID
`TEORI.md`, rumus inti, cara asumsi diuji)** · baseline & skor backtest · kalibrasi · keterbatasan &
risiko · versi, tanggal, `dataSnapshot`, commit git.

### 7.7 Ekspor untuk Rust

| Jenis model | Ekspor | Dijalankan oleh |
|---|---|---|
| scikit-learn | ONNX (skl2onnx) | `ort` |
| LightGBM | ONNX (onnxmltools) | `ort` |
| PyTorch (IndoBERT, GNN) | ONNX (`torch.onnx`) | `ort` |
| HMM / parameter statistik | JSON parameter | Diimplementasikan langsung di Rust (algoritma forward) |
| Kuantil conformal | JSON residual quantile | Rust |

Untuk setiap ekspor disimpan "golden output" Python pada data uji. CI Rust membandingkannya (NFR-17).

### 7.8 Tempat kerja

| Pekerjaan | Tempat |
|---|---|
| Pipeline, eksplorasi, model klasik | Laptop (CPU) |
| IndoBERT, GNN, CNN | Kaggle GPU (dikirim dengan `kaggle kernels push`); cadangan Colab |
| Inferensi harian | GitHub Actions (CPU) |
| Pelabelan teks | Label Studio lokal (open source) |

Tidak memakai API LLM berbayar, termasuk untuk pelabelan (ADR-09).

---

## 8. Lingkungan Kerja, CI/CD & Konvensi

### 8.1 Setup laptop (Windows)

| Alat | Status | Catatan |
|---|---|---|
| Node.js 24 + pnpm 9 | ✅ | — |
| Python 3.12 + uv | ✅ | `uv sync` di root untuk seluruh workspace Python |
| Rust (rustup, toolchain stable MSVC) | ⬜ | Di Windows butuh **Visual Studio Build Tools (C++)** |
| Kaggle CLI | ⬜ | `uv tool install kaggle`; token API kamu yang membuat di akun Kaggle |
| Hugging Face CLI | ⬜ | `uv tool install huggingface_hub`, lalu `hf auth login` |
| Label Studio | ⬜ | Dipasang saat SP-6 |
| DuckDB CLI | ⬜ | Opsional, untuk eksplorasi |

Laptop: Intel Arc (tanpa CUDA), RAM 16 GB → cukup untuk pipeline & model klasik; deep learning di Kaggle.

### 8.2 Secret

| Secret | Dipakai oleh | Disimpan di |
|---|---|---|
| `DATABASE_URL` (role `web_reader`) | Vercel | Env Vercel |
| `PIPELINE_DATABASE_URL` (role `pipeline_writer`) | GitHub Actions | GitHub Secrets |
| `HF_TOKEN` (fine-grained, tulis hanya ke dataset lake) | Pipeline, inferensi | GitHub Secrets, `pipeline/.env` |
| `HF_LAKE_REPO` (bukan secret, mis. `username/machine-indonesia`) | Pipeline | GitHub Variables, `pipeline/.env` |
| `BPS_API_KEY`, `EXCHANGERATE_API_KEY` | Pipeline | GitHub Secrets (key ExchangeRate-API bernama `EXCHANGE_API_KEY`, dipetakan di `daily.yml`), `pipeline/.env` |

`pipeline/.env` dibuat dari `pipeline/.env.example` dan dibaca lewat `uv run --env-file pipeline/.env ...`.
| Token Kaggle | Laptop | File konfigurasi Kaggle di folder user |

### 8.3 Workflow GitHub Actions

| Workflow | Pemicu | Isi |
|---|---|---|
| `web-ci.yml` | PR & push (path `web/`) | Di `web/`: `pnpm install --frozen-lockfile` (ikut `prisma generate`), `tsc --noEmit`, ESLint, `next build`. Build me-*prerender* halaman dari Neon, jadi butuh secret `DATABASE_URL` role `web_reader` |
| `python-ci.yml` | PR & push (path `pipeline/`, `ml/`) | `uv sync`, ruff, pytest, `dbt build` dengan data fixture |
| `rust-ci.yml` | PR & push (path `inference/`) | `cargo fmt --check`, `cargo clippy -D warnings`, `cargo test` (termasuk parity) |
| `daily.yml` | Jadwal 12.00 UTC (19.00 WIB) + manual | Flow §4.4; `concurrency` mencegah run bertumpuk |
| `train-dispatch.yml` | Manual | Latih ulang model CPU, catat ke MLflow artifact, buka PR update `models.yaml` |

### 8.4 Konvensi
- **Branch:** `main` = produksi, `develop` = integrasi, `feat/sp{n}-{topik}` per pekerjaan; merge via PR.
- **Commit:** format `tipe(scope): ringkasan`, mis. `feat(pipeline): merge bitemporal`.
- **Kualitas kode:** TypeScript strict; Python ruff + type hint; Rust clippy tanpa warning.
- **Tes:** setiap parser sumber punya tes dengan respons yang direkam; merge SCD2 dan `as_of` wajib
  punya unit test; setiap model punya tes "smoke" yang melatih pada data kecil.
- **Teori:** desain singkat setiap SP memuat bagian "Dasar teori" berisi ID dari `TEORI.md` (lihat
  checklist `TEORI.md` §9). Setiap rumus yang diimplementasikan sendiri (`TEORI.md` §8) punya unit
  test yang membuktikan kebenarannya, bukan hanya tes "jalan tanpa error".
- **Dokumen:** setiap sub-proyek selesai → update status di dokumen ini + model card bila ada model +
  `TEORI.md` bila SP memakai teori baru.

---

## 9. Roadmap Sub-Proyek

Setiap sub-proyek: **desain singkat (termasuk "Dasar teori", `TEORI.md` §9) disetujui → implementasi →
Definition of Done (DoD) terpenuhi → status di dokumen ini diperbarui.** Ukuran: S (kecil), M (sedang),
L (besar).

```mermaid
flowchart LR
  SP0[SP-0 Beres-beres] --> SP1[SP-1 Fondasi data]
  SP1 --> SP2[SP-2 Ledger + MLOps]
  SP2 --> SP3[SP-3 Rupiah Radar]
  SP3 --> SP4[SP-4 Rust serving]
  SP4 --> SP5[SP-5 Inflasi Hari Ini]
  SP4 --> SP6[SP-6 Hawk-o-meter]
  SP6 --> SP7[SP-7 Sentimen berita]
  SP5 --> SP8[SP-8 Peta Rambatan Harga]
  SP5 --> SP9[SP-9 Simulator kebijakan]
  SP6 --> SP10[SP-10 Paradoks SMK]
  SP8 --> SP11[SP-11 Night lights]
```

### SP-0 · Beres-beres (S)
**Tujuan:** fondasi web sehat sebelum menambah bahasa baru.

- [x] Pindahkan situs ke `web/`; siapkan folder `pipeline/`, `ml/`, `inference/` (README) dan `.gitignore` root untuk Python, Rust, data & model (ADR-08)
- [x] Pilih **pnpm**: hapus `package-lock.json`, buat `web/pnpm-lock.yaml`, `postinstall: prisma generate` (B-06)
- [x] ESLint 9 flat config (`eslint-config-next` 16.1.4) + script `lint` & `typecheck`; 0 error, 0 warning (B-07)
- [x] Hapus kode mati di `web/`: `app/Economic.tsx`, `components/Navigation.tsx`, `components/FloatingLines.tsx` + dependensi `three`/`@types/three`, `services/economic/worldbank-api-cb.ts`, `scripts/update-data-cb.ts`, folder `generated/prisma` (B-04)
- [x] Hapus dependensi `@prisma/adapter-pg` v7 yang tidak dipakai & tidak cocok dengan Prisma 5 (B-12)
- [x] `db:seed` → `scripts/seed-fx-history.ts` (backfill kurs Frankfurter, dipindah dari `services/`) (B-05)
- [x] Hapus blok `cron` di `package.json` (B-01; penjadwalan pindah ke GitHub Actions di SP-1)
- [x] Kurangi logging; error dicatat lewat `lib/errors.ts` tanpa URL (URL BPS & ExchangeRate-API memuat API key) (B-10)
- [x] Route cron menolak request bila `ADMIN_SECRET`/`CRON_SECRET` kosong (sebelumnya header `Bearer undefined` lolos)
- [x] Role Neon `web_reader` (SELECT saja) dan `pipeline_writer` (SELECT/INSERT/UPDATE/DELETE, tanpa DDL) dibuat lewat SQL Editor, karena role dari Console otomatis `neon_superuser`. Diverifikasi 14 Des 2026: build & halaman jalan dengan `web_reader`; secret CI `DATABASE_URL` terpasang (NFR-06)
- [x] `web-ci.yml`: install, typecheck, lint; build hanya jika secret `DATABASE_URL` (role `web_reader`) tersedia
- [x] README proyek (Inggris): tujuan, roadmap, struktur, cara menjalankan, sumber data; `LICENSE` MIT; `web/.env.example` (B-11)
- [ ] Opsional: pindah Neon ke region Singapura (B-09) **[REVIEW]**

**DoD:** `pnpm lint`, `tsc`, `next build` lulus lokal & CI; situs berjalan seperti sebelumnya.

### SP-1 · Fondasi Data (L)
**Tujuan:** semua data mengalir lewat pipeline Python bitemporal; web hanya membaca.

Dipecah menjadi tiga tahap, masing-masing satu atau beberapa PR kecil (diputuskan 14 Des 2026):
- **SP-1a:** fondasi lake, 4 sumber lama (S-01–S-04), arsip berita (S-10), `manual_overrides`, uji
  kualitas, `daily.yml`, dan ekspor ke tabel Neon yang sudah ada. Tampilan web tidak berubah, tapi
  datanya sudah lewat pipeline.
- **SP-1b:** sumber yang dibutuhkan SP-3 dan SP-6: BI-Rate, siaran pers, JISDOR (S-07–S-09).
- **SP-1c:** IHK bulanan (S-05), PIHPS (S-06), halaman `/pipeline`, riwayat revisi.

- [x] [1a] Inisialisasi uv workspace (`pipeline/`, `ml/`) + `python-ci.yml`
- [x] [1a] Modul `lake/`: penyimpanan Bronze, merge SCD2, `as_of`, sinkronisasi dataset HF privat (+ unit test). Sinkronisasi diuji dengan hub tiruan; uji ke HF sungguhan lewat `hf_sync check` setelah `HF_TOKEN` ada
- [x] [1a] Port sumber yang sudah ada: S-01 (+ arsip rilis WDI untuk `as_of`), S-02, S-03, S-04 (+ tes dengan respons rekaman)
- [x] [1a] `manual_overrides.yaml` menggantikan angka 2025 yang di-hardcode (B-03, S-11). Kosong: World Bank sudah merilis angka resmi 2025
- [x] [1a] S-10 arsip berita (XML mentah di Bronze, judul di `silver/news`)
- [x] [1a] Kontrak pandera + uji kualitas §6.4 (freshness & lonjakan baru dilaporkan di ringkasan run; tabel `DataQualityCheck` di SP-1c)
- [x] [1a] Aset Dagster + `daily.yml`. Run pertama: dispatch manual dengan `backfill`
- [x] [1a] Ekspor ke tabel Neon yang sudah ada (§6.5): diff, tanpa DELETE, ada mode `dry-run`
- [x] [1b] S-07/S-08 BI-Rate + siaran pers, S-09 JISDOR. Diuji ke bi.go.id 16 Des 2026; siaran pers lama masuk bertahap, 40 per run
- [x] [1c] S-05 IHK bulanan BPS. Diuji 27 Des 2026: m-to-m yang dihitung dari indeks cocok dengan angka terbitan BPS di 5.134 titik (selisih ≤ 0,005)
- [x] [1c] S-06 PIHPS, harian dan histori langsung dari BI (bukan impor arsip). **Verifikasi** 27 Des 2026: 14 sampel komoditas-bulan acak 2018–2026, 35.019 harga, semuanya sama dengan arsip v0rein/harga-pangan
- [x] [1c] Proyek dbt Silver → Gold (`pipeline/dbt`): `series`, `observation`, `observation_revision`, `food_price_weekly`, `food_price_daily` + uji dbt. Gold dibangun ulang tiap run dan tidak didorong ke dataset HF
- [x] [1c] Ekspor Gold → tabel Neon baru (§6.5) + migrasi Prisma `20261227150000_pipeline_tables`. Migrasi diterapkan pemilik database (`pnpm exec prisma migrate deploy`) sebelum rilis ke `main`; sebelum itu ekspor Gold dilewati dengan pesan
- [x] [1c] Halaman `/pipeline` (F-32) dan "Riwayat revisi" (F-20e)
- [x] [1c] Inflasi bulanan di `/economic` (F-18)
- [x] Hapus ingest TypeScript (`/api/cron/update`, `scripts/update-data.ts`) setelah pipeline stabil 7 hari. Dihapus 29 Des 2026, setelah 11 run terjadwal berturut-turut sukses (18–28 Des)

Keputusan SP-1a (disetujui 14 Des 2026):
- `series_id`: `wb.cpi.inflation`, `wb.gdp.current_usd`, `wb.gdp.real_growth`,
  `bps.cpi.inflation.dec_yoy`, `fx.usd_idr`, `bps.unemployment.education.{1-6}` (`catalog.py`).
- `manual_overrides.yaml` kosong; angka 2025 di web memakai rilis resmi World Bank.
- `known_from` perkiraan: arsip WDI = tanggal 1 bulan rilis; histori Frankfurter dari Neon = awal
  hari berikutnya (UTC). Baris ExchangeRate-API memakai waktu ambil asli.
- Frankfurter hanya mengisi hari kerja setelah hari terakhir yang diketahui; lubang lama tidak
  dicoba ulang.
- Ekspor Neon: diff tanpa DELETE, tahun ≥ 1990, kurs dicocokkan per hari kalender, langsung
  `apply` dari `daily.yml`.
- Run harian menolak lake kosong; run pertama = dispatch manual dengan `backfill`.
- Backfill bersifat semua atau tidak sama sekali: satu sumber gagal → tidak ada yang disimpan, karena
  lake yang terisi sebagian tidak bisa di-backfill lagi. Arsip WDI diambil per indikator untuk semua
  rilis sekaligus (`version/all`); permintaan per rilis sering macet (run 16 Des 2026 dibatalkan).

Desain SP-1b (disetujui 16 Des 2026):
- **Seri:** `bi.policy_rate` (frekuensi `event`: berlaku sampai keputusan berikutnya) dan `fx.jisdor`
  (harian). JISDOR dipisah dari `fx.usd_idr` karena definisinya berbeda: kurs dari transaksi spot
  antarbank, calon target SP-3.
- **Ambil data:** tiap run membaca satu halaman per seri (10 baris terbaru). Histori diambil lewat
  tombol "Unduh" hanya bila Silver kosong atau berakhir sebelum baris tertua di halaman, jadi lubang
  data tertutup sendiri tanpa flag `backfill`.
- **`known_from`:** baris yang dibaca pada harinya memakai waktu ambil asli; baris lama memakai awal
  hari UTC berikutnya dan ditandai perkiraan (sedikit terlambat, tidak pernah terlalu awal).
- **Siaran pers:** satu teks per keputusan, hanya ditambah, maksimal 40 per run dari yang terbaru.
  Bila semua teks sudah ada, halaman siaran pers tidak diakses.
- **Batasan:** April–Juli 2016 berisi BI 7-Day Reverse Repo Rate, padahal suku bunga kebijakan
  resminya masih BI Rate 12 bulan. SP-6 harus memperlakukan empat RDG itu secara khusus.
- **Dasar teori:** DB-1 & DB-2 (versi bitemporal, satu transaksi), DB-3 (`as_of` + ASOF JOIN untuk
  seri kejadian), DE-2 (run ulang tidak mengubah apa pun), DE-3 (kegagalan satu sumber terisolasi),
  DE-4 (kontrak, rentang, freshness 50 hari untuk RDG), DE-6 (`raw_ref` ke Bronze).

Desain SP-1c (disetujui 27 Des 2026):
- **Seri IHK:** `bps.cpi.{index,mtm,yoy}.{wilayah}` dan `bps.cpi.{index,yoy}.group{01-11}.{wilayah}`.
  Wilayah memakai kode BPS 4 digit (`0000` nasional, `3578` Surabaya; `pipeline/.../data/regions.csv`).
- **Ambil IHK:** tiap run mengambil tahun dari bulan terakhir yang tersimpan sampai tahun berjalan;
  tabel yang belum ada di Silver diambil dari tahun pertamanya.
- **Seri PIHPS:** `pihps.trad.{komoditas}.{wilayah}`, pasar tradisional saja.
- **Ambil PIHPS:** tiap run mengambil ulang 30 hari terakhir (BI merevisi harga sampai ±15 hari) dan
  menambah 12 bulan histori per run, mundur dari hari tertua yang tersimpan sampai 2018. Rencana awal
  24 bulan per run; diubah karena BI butuh ±3 detik per komoditas per bulan.
- **`known_from` histori (perkiraan):** IHK = awal tanggal 11 bulan berikutnya, karena rilis pernah
  mundur ke 8 April 2025 dan 9 Mei 2022 (rencana awal tanggal 5, terlalu awal). PIHPS = tanggal harga
  + 14 hari (99% harga terbit dalam 13 hari). Setelah impor pertama: waktu ambil asli.
- **Penyimpanan:** Silver PIHPS dipecah per tahun (`source=pihps/year=2026`), jadi run harian hanya
  menulis ulang ±0,5 MB, bukan seluruh 6,2 juta baris.
- **Batasan:** harga yang ditarik BI tidak dihapus dari Silver; PIHPS masih memakai dua provinsi Papua
  lama; IHK per kota baru ada sejak 2024 (kecuali m-to-m).
- **Dasar teori:** DB-1 & DB-2 (satu versi terbuka per kunci, satu merge per batch, satu commit per
  run), DB-3 (`known_from` tidak pernah terlalu awal), DB-5 (Silver ternormalisasi, Gold/Neon untuk
  dibaca), DB-8 (partisi per tahun, urut `series_id`), DE-1 & DE-2 (Gold dibangun ulang dari Silver;
  jendela 30 hari idempoten), DE-3 (kegagalan histori tidak menggagalkan data terbaru), DE-4
  (kontrak, rentang, kelengkapan ≥ 80% median 30 hari, freshness 45 hari/5 hari kerja), DE-5 & H-11
  (robust z untuk lonjakan harga nasional), DE-6 (`raw_ref` ke Bronze).

**DoD:** `daily.yml` sukses 7 hari berturut-turut; seluruh halaman membaca data dari pipeline; uji
`as_of` lulus; Neon < 500 MB; `/pipeline` menampilkan status nyata.

### SP-2 · Ledger + MLOps (M)
**Tujuan:** infrastruktur evaluasi & pencatatan yang dipakai semua model.

- [ ] `ml/common`: pembangun fitur `as_of`, rolling-origin backtest, metrik §7.4, baseline §7.3
- [ ] Integrasi MLflow (lokal + artifact di CI)
- [ ] Tabel `Forecast`, `ForecastScore`, `ModelVersion` + role append-only
- [ ] Penulis Ledger (sementara di Python) + hash chain + commit head harian
- [ ] Job penilaian prediksi jatuh tempo
- [ ] Template model card
- [ ] Halaman `/models` (F-31)
- [ ] Uji coba end-to-end dengan **baseline saja** (naive & Chronos untuk kurs)

**DoD:** baseline kurs tercatat harian di Ledger, dinilai otomatis, tampil di `/models`; hash chain
dapat diverifikasi ulang dengan script.

### SP-3 · Rupiah Stress Radar (M)
**Tujuan:** model pertama yang dilatih sendiri, end-to-end.

- [ ] Fitur: return kurs, volatilitas, selisih BI-Rate vs Fed, harga minyak bila tersedia
- [ ] Model rezim: HMM / Markov-switching (2–3 rezim)
- [ ] Model distribusi: LightGBM quantile 1–30 hari + kalibrasi conformal (EnbPI)
- [ ] Backtest vs naive, ARIMA/GARCH, Chronos
- [ ] Model card + disclaimer
- [ ] Inferensi harian (Python dulu) → Ledger
- [ ] UI F-19: rezim saat ini, fan chart, peluang melewati ambang

**DoD:** lolos §7.5 atau tampil sebagai baseline dengan dokumentasi; prediksi harian tercatat.

### SP-4 · Rust Serving (M)
**Tujuan:** inferensi harian dipindah ke Rust.

- [ ] Workspace Cargo + `rust-ci.yml`
- [ ] Crate `i360-infer`: baca Gold (Parquet/DuckDB), muat ONNX (`ort`) & parameter JSON, hitung, tulis Ledger
- [ ] Implementasi HMM forward + kuantil conformal di Rust
- [ ] Golden output Python + parity test (NFR-17)
- [ ] `daily.yml` memanggil binary Rust; jalur Python jadi cadangan
- [ ] Catat perbandingan waktu & memori Python vs Rust di README

**DoD:** 7 hari inferensi harian lewat Rust tanpa selisih parity.

### SP-5 · Inflasi Hari Ini (L)
- [ ] Fitur PIHPS harian → agregat bulanan berbobot (perkiraan bobot IHK), momentum dalam bulan
- [ ] Fitur kalender Ramadan/Lebaran, BI-Rate, kurs
- [ ] Model: regresi MIDAS / LightGBM per horizon, ensemble; target inflasi bulanan BPS per kota & kelompok makanan
- [ ] Backtest 2021–sekarang dengan `as_of`
- [ ] Ekspor ONNX → Rust → Ledger
- [ ] UI F-07 & F-20a + skor setelah rilis BPS

**DoD:** §7.5; minimal satu siklus rilis BPS tercatat dan dinilai.

### SP-6 · Hawk-o-meter (L)
- [ ] Korpus kalimat siaran pers RDG dari Bronze
- [ ] Pedoman label (hawkish/dovish/netral) + Label Studio; target ±1.500 kalimat dengan active learning
- [ ] Fine-tune `indobenchmark/indobert-base-p2` di Kaggle; baseline kamus & TF-IDF
- [ ] Agregasi kalimat → skor dokumen; model keputusan RDG (ordered logit / GBM)
- [ ] Ekspor ONNX; inferensi CPU di Rust
- [ ] Publikasi model ke HF Hub (publik bila lisensi teks mengizinkan **[REVIEW]**)
- [ ] UI F-20b

**DoD:** §7.5 untuk klasifikasi kalimat & prediksi keputusan; satu RDG baru diprediksi sebelum diumumkan.

### SP-7 · Indeks Sentimen Berita (M)
Prasyarat: arsip berita ≥ 6 bulan (dimulai di SP-1).
- [ ] Label sentimen domain ekonomi (memakai ulang alur SP-6)
- [ ] Fine-tune IndoBERT topik + sentimen
- [ ] Indeks harian; uji Granger & tambahan akurasi untuk SP-3/SP-5
- [ ] UI F-20c

**DoD:** indeks harian live + laporan jujur apakah indeks membantu prediksi atau tidak.

### SP-8 · Peta Rambatan Harga (L)
- [ ] Graf kota: jarak, pulau, jalur darat/laut
- [ ] STGNN (A3T-GCN / Graph WaveNet) di Kaggle; baseline LightGBM global
- [ ] Analisis "kota pemimpin" (atensi / Granger)
- [ ] Ekspor ONNX → Rust; agregat ke Neon
- [ ] Halaman `/pangan` dengan peta animasi (F-30)

**DoD:** §7.5 untuk prediksi 7 hari; peta menampilkan data nyata.

### SP-9 · Simulator Kebijakan (M)
- [ ] Desain identifikasi: dose-response DiD untuk BBM 2022; local projections untuk BI-Rate
- [ ] Model kecil → ONNX/parameter → crate `i360-sim-wasm` (`tract` + `wasm-bindgen`)
- [ ] Integrasi di Next.js + fallback tabel pra-hitung
- [ ] Penjelasan metodologi & keterbatasan di UI

**DoD:** simulator berjalan di browser; hasil sama dengan Python (parity).

### SP-10 · Paradoks SMK (L)
- [ ] Putuskan sumber lowongan yang patuh ToS **[REVIEW]**
- [ ] Taksonomi skill + label NER
- [ ] Fine-tune IndoBERT token classification; matching lowongan ↔ jurusan SMK
- [ ] Indeks ketidakcocokan + UI F-26

**DoD:** indeks tampil dengan metodologi & keterbatasan; tidak ada data yang melanggar ToS.

### SP-11 · Night Lights (L, stretch)
- [ ] Akses Earth Engine (non-komersial)
- [ ] Agregat radiance per kabupaten/kota; target PDRB BPS
- [ ] Model GBM pada agregat; CNN pada tile sebagai eksperimen lanjutan
- [ ] Nowcast PDRB bulanan + peta

**DoD:** §7.5 terhadap baseline tren; peta live.

---

## 10. Keputusan Arsitektur (ADR)

| ID | Keputusan | Alasan |
|---|---|---|
| ADR-01 | **Hybrid**: Python (data & training), Rust (inferensi & WASM), TypeScript (web) | Python untuk ekosistem ML; Rust untuk serving cepat; web tetap ringan |
| ADR-02 | **Hanya paket gratis** | Batasan proyek |
| ADR-03 | Lake = Parquet + DuckDB di **dataset privat Hugging Face**; Neon hanya serving (≤ 500 MB) | Neon gratis 1 GB; HF privat gratis 100 GB dan punya versi |
| ADR-04 | Semua observasi **bitemporal (SCD2)**, tidak pernah ditimpa | Backtest bebas look-ahead; riwayat revisi |
| ADR-05 | Inferensi **batch harian**; interaktif hanya lewat WASM di browser | Tidak ada server Python/Rust gratis yang selalu hidup |
| ADR-06 | GPU dari **Kaggle**, cadangan Colab | Kuota jelas ±30 jam/minggu |
| ADR-07 | Ledger **append-only + hash chain** + head harian di git | Rekam jejak dapat diverifikasi publik |
| ADR-08 | **Monorepo, satu folder per bagian**: `web/` (pnpm), `pipeline/` + `ml/` (uv workspace), `inference/` (Cargo workspace). Data & file model tidak di git (ADR-03) | Kontrak web ↔ pipeline berubah dalam satu PR; satu link portofolio menunjukkan sistem utuh; secret & workflow di satu tempat. Repo tetap kecil karena hanya berisi kode |
| ADR-09 | Pelabelan **manual** (Label Studio), tanpa API LLM | Model benar-benar milik sendiri; gratis |
| ADR-10 | Model yang gagal syarat promosi tidak tampil; baseline yang tampil | Kejujuran evaluasi |
| ADR-11 | Ingest TypeScript dihentikan setelah SP-1 | Satu jalur data |

---

## 11. Keputusan Terbuka [REVIEW]

| ID | Pertanyaan | Dampak | Usulan default |
|---|---|---|---|
| OD-1 | ~~Repo dijadikan publik?~~ **Diputuskan 14 Des 2026: publik** | GitHub Actions gratis tanpa batas hanya di repo publik; repo privat memakai kuota menit bulanan | Dibuka publik di akhir SP-0. Riwayat git sudah dicek 14 Des 2026: tidak ada nilai secret `.env` yang pernah ter-commit |
| OD-2 | ~~Seberapa nyaman dengan Rust?~~ **Diputuskan 14 Des 2026: data & ML hanya Python + Rust; web tetap TypeScript** | Menentukan kecepatan SP-4 | SP-4 tetap setelah SP-3; belajar Rust sambil SP-1–SP-3 |
| OD-3 | Lisensi repo & dataset turunan publik? | Data BI/BPS mungkin punya syarat redistribusi | Kode MIT; dataset tetap privat sampai lisensi dicek |
| OD-4 | Pindah Neon ke region Singapura? | Latensi dari Indonesia | Ya, saat SP-0 (gratis, perlu dump/restore) |
| OD-5 | Google Trends dipakai? | Tidak ada API gratis yang stabil | Tidak, kecuali unduhan manual |
| OD-6 | ~~Deploy ke Vercel kapan?~~ **Diputuskan 14 Des 2026: saat dibutuhkan, dilakukan pemilik repo** | Situs belum online | Root Directory = `web`; env `DATABASE_URL` role `web_reader`; Ignored Build Step supaya hanya build bila `web/` berubah (pipeline akan commit harian) |
| OD-7 | ~~Tabel `CommodityPrice` dipakai atau dihapus?~~ **Diputuskan 14 Des 2026: dipakai** | Skema | Bentuk kolomnya disesuaikan saat ekspor PIHPS (SP-1c) |

---

## 12. Risiko

| Risiko | Kemungkinan | Dampak | Mitigasi |
|---|---|---|---|
| Sumber mengubah format/API | Tinggi | Pipeline gagal | Kontrak pandera, Bronze tetap tersimpan, tes rekaman |
| ToS melarang scraping | Sedang | Sumber hilang | Cek sebelum membangun; pilih API resmi |
| Arsip PIHPS pihak ketiga tidak akurat | Sedang | Model salah | Verifikasi sampel (SP-1) |
| Sampel kecil (RDG ±120, IHK bulanan ±100) | Pasti | Model tidak stabil | Model sederhana, baseline kuat, interval |
| Foundation model menang | Mungkin | "Model sendiri kalah" | Dilaporkan jujur; nilai tambah ada di fitur lokal & pipeline |
| Kuota gratis berubah | Sedang | Biaya / layanan berhenti | Pantau di `/pipeline`; arsitektur tidak terkunci ke satu vendor |
| Workflow terjadwal dimatikan GitHub setelah 60 hari repo publik tanpa aktivitas | Sedang | Pipeline berhenti diam-diam | Peringatan freshness; cek rutin |
| Scope terlalu besar | Tinggi | Tidak selesai | Urutan sub-proyek + DoD; setiap SP bernilai sendiri |

---

## 13. Backlog Teknis

| # | Temuan | Ditangani di |
|---|---|---|
| B-01 | Blok `cron` di `package.json` tidak dibaca Vercel & menunjuk path yang salah | SP-0 (hapus), SP-1 (GitHub Actions) |
| B-02 | Endpoint cron tidak meng-update data pengangguran | SP-1 (digantikan pipeline) |
| B-03 | Angka 2025 di-hardcode di `worldbank-api.ts` | SP-1 (`manual_overrides.yaml`) |
| B-04 | Kode tidak terpakai (lihat SP-0) | SP-0 |
| B-05 | `db:seed` menunjuk file yang tidak ada | SP-0 |
| B-06 | `package-lock.json` (npm) tapi dijalankan dengan pnpm | SP-0 |
| B-07 | `next lint` sudah dihapus di Next 16; belum ada ESLint | SP-0 |
| B-08 | Belum ada test otomatis | SP-0 (web CI), SP-1 dst. |
| B-09 | Neon di us-east-1, pengguna di Indonesia | SP-0 (OD-4) |
| B-10 | Log respons API terlalu ramai | SP-0 |
| B-11 | README bawaan create-next-app | SP-0 |
| B-12 | `@prisma/adapter-pg` v7 terpasang tapi tidak dipakai & beda versi dengan Prisma 5 | SP-0 |
