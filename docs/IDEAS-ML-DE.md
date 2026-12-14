# Indonesia360 × ML/Data Engineering: Brainstorm Ide (Draft v0.1)

> Draft untuk direview. Tujuannya membuat Indonesia360 jadi portfolio **ML engineer / data engineer**,
> dengan model yang **dilatih sendiri**, bukan sekadar memanggil API AI.
> Bagian bertanda **[REVIEW]** perlu kamu putuskan.

---

## 0. Cek realita dulu: data sekarang belum cukup untuk ML

| Tabel di DB | Baris | Frekuensi | Cukup untuk melatih model? |
|---|---|---|---|
| `InflationData` | 36 | tahunan | ❌ |
| `GDPData` | 36 | tahunan | ❌ |
| `UnemploymentData` | 6 jenjang × tahun sejak 2015 | tahunan | ❌ |
| `ExchangeRate` | 5.339 | harian | ✅ |

**Artinya:** langkah pertama adalah mengumpulkan data berfrekuensi tinggi. Ini bukan hambatan,
justru inti cerita portfolio-nya: *"Saya membangun pipeline yang membuat ML jadi mungkin, lalu
melatih modelnya."*

### Sumber data baru yang ditemukan

| Sumber | Isi | Frekuensi | Catatan |
|---|---|---|---|
| **PIHPS Bank Indonesia** ([bi.go.id/hargapangan](https://www.bi.go.id/hargapangan)) | Harga pangan strategis di pasar tradisional | Harian, per kota | Ada arsip Parquet pihak ketiga ([v0rein/harga-pangan](https://github.com/v0rein/harga-pangan)): **17,2 juta baris, Jan 2018–Nov 2026, 170 kota/kabupaten**, plus selisih harga produsen→eceran, lisensi MIT. Repo baru (Nov 2026, 0 bintang): **cocokkan sampelnya dengan sumber resmi** sebelum dipakai |
| **BPS WebAPI** | IHK/inflasi bulanan per kota & per kelompok pengeluaran | Bulanan | API key BPS sudah ada di `.env` |
| **BI-Rate + siaran pers RDG** ([histori](https://www.bi.go.id/id/statistik/indikator/bi-rate.aspx)) | Keputusan suku bunga + teks lengkap pertimbangannya | ±Bulanan | Tiap baris histori punya tautan siaran pers. Terbaru: naik 25 bps ke **6,00%** (18 Nov 2026) |
| **JISDOR** | Kurs referensi BI | Harian | Rp 18.387 per 10 Des 2026 |
| **Google Trends** | Minat pencarian ("harga cabai", "PHK", "loker") | Mingguan | Sinyal populer di literatur nowcasting |
| **Google News RSS** | Berita ekonomi | Harian | Sudah dipakai, tapi **belum diarsipkan**. Mulai simpan sekarang, karena nanti jadi data latih |
| **VIIRS night lights** | Cahaya malam dari satelit | Bulanan | Berat, untuk ide paling ambisius |

---

## 1. Ringkasan Ide

| # | Ide | Jenis | Wow | Kelayakan | Menonjolkan |
|---|---|---|---|---|---|
| I-1 | **Inflasi Hari Ini**: nowcast inflasi sebelum BPS rilis | Time series / tabular | ★★★★ | ★★★★ | ML + DE |
| I-2 | **Hawk-o-meter BI**: fine-tune IndoBERT + prediksi keputusan RDG | NLP + klasifikasi | ★★★★★ | ★★★★ | ML (deep learning) |
| I-3 | **Rupiah Stress Radar**: deteksi rezim + interval terkalibrasi | Probabilistik | ★★★★ | ★★★★★ | ML |
| I-4 | **Peta Rambatan Harga**: graph neural network antar kota | Spatio-temporal GNN | ★★★★★ | ★★★ | ML (riset) |
| I-5 | **Indeks Sentimen Berita Ekonomi** | NLP + ekonometrika | ★★★ | ★★★★ | ML + DE |
| I-6 | **Simulator Kebijakan**: "bagaimana jika BBM tidak naik?" | Causal inference | ★★★★ | ★★★ | ML (kausal) |
| I-7 | **Paradoks SMK**: indeks ketidakcocokan skill | NLP ekstraksi skill | ★★★★ | ★★ | ML + DE |
| I-8 | **Ekonomi dari Luar Angkasa**: night lights → PDB daerah | Computer vision | ★★★★★ | ★★ | ML (CV) |
| D-1 | **Mesin Waktu Data**: penyimpanan bitemporal/vintage | Arsitektur data | ★★★★ | ★★★★ | DE |
| D-2 | **Lakehouse + orkestrasi berbasis aset** | Pipeline | ★★★ | ★★★★ | DE |
| D-3 | **Feature store + MLOps loop** | MLOps | ★★★ | ★★★★ | ML eng |
| D-4 | **Prediction Ledger**: rekam jejak prediksi publik | Benang merah | ★★★★★ | ★★★★★ | Semua |

---

## 2. Ide ML (model dilatih sendiri)

### I-1 · Inflasi Hari Ini (nowcasting)
- **Apa:** setiap hari dasbor menampilkan estimasi inflasi bulan berjalan (nasional, per kota, kelompok
  makanan) **sebelum BPS merilis angka resminya**. Setelah rilis, tampil selisih tebakan vs angka resmi.
- **Data:** PIHPS harian (fitur), IHK bulanan BPS (target), JISDOR, BI-Rate, Google Trends, kalender.
- **Model:**
  - Baseline: seasonal naive, AR/ARIMA.
  - Model kamu: LightGBM per horizon, regresi MIDAS (data campuran harian→bulanan), atau dynamic
    factor model. Lalu di-ensemble.
- **Treatment custom:** fitur **Ramadan/Lebaran** (hari raya yang bergeser tiap tahun, efek musiman
  terbesar di Indonesia), bobot komoditas mengikuti bobot IHK, momentum harga di dalam bulan, quantile
  loss untuk interval.
- **Evaluasi:** rolling-origin backtest 2021–2026 memakai data *vintage* (D-1) supaya tidak bocor.
- **Skill yang terlihat:** mixed-frequency modelling, feature engineering, backtesting yang jujur.
- **Referensi:** [OECD Weekly Tracker (VoxEU)](https://cepr.org/voxeu/columns/tracking-gdp-using-google-trends-and-machine-learning-new-oecd-model),
  [OECD paper](https://www.oecd.org/content/dam/oecd/en/publications/reports/2020/12/tracking-activity-in-real-time-with-google-trends_5f908d39/6b9c7518-en.pdf),
  [IMF: Nowcasting with Google Trends & ML](https://ccamtac.imf.org/content/dam/CCAMTAC/Home/Technical-Assistance/Research-Seminar/FY25/Summaries/Nowcasting%20with%20Google%20trends%20and%20ML.pdf),
  [Neural network inflation nowcasting](https://arches.union.edu/do/54193/iiif/2c075ed8-19c9-4c82-b6dc-1a276e3f2a4a/full/full/0/2023_LiS_Economics.pdf).

### I-2 · Hawk-o-meter Bank Indonesia
- **Apa:** (1) skor nada **hawkish/dovish** untuk setiap siaran pers RDG, (2) probabilitas keputusan RDG
  berikutnya: **naik / tetap / turun**. Momennya pas: BI baru menaikkan BI-Rate ke 6,00% (Nov 2026).
- **Data:** siaran pers RDG (±10+ tahun, ribuan kalimat), histori BI-Rate, inflasi vs sasaran 2,5±1%,
  kurs, suku bunga The Fed.
- **Model:**
  - Tahap 1: **fine-tune IndoBERT** (`indobenchmark/indobert-base-p2`) untuk klasifikasi kalimat 3 kelas.
    Kamu melabeli ±1.500 kalimat sendiri (bisa dipercepat dengan active learning; LLM boleh jadi
    pelabel awal, tapi divalidasi manual. Model finalnya tetap milikmu).
  - Tahap 2: ordered logit atau gradient boosting dengan fitur skor nada + makro untuk memprediksi
    keputusan berikutnya.
- **Treatment custom:** skema label sendiri, agregasi kalimat→dokumen berbobot topik
  (inflasi/kurs/pertumbuhan), kalibrasi probabilitas.
- **Jujur soal data:** hanya ±120 keputusan RDG, jadi tahap 2 harus model sederhana + validasi time-series.
- **Referensi:** [DIW: Dovish Coos or Hawkish Screech?](https://www.diw.de/documents/publikationen/73/diw_01.c.972687.de/dp2137.pdf)
  (fine-tune transformer pada komunikasi ECB),
  [BIS WP 1023](https://www.bis.org/publications/working-paper-1023-monetary-policy-press-releases-international-comparison.pdf),
  [ECB WP 2085](https://www.ecb.europa.eu/pub/pdf/scpwps/ecb.wp2085.en.pdf),
  [BERT central bank sentiment](https://papers.ssrn.com/sol3/Delivery.cfm?abstractid=4229785),
  [IndoBERT vs mBERT untuk berita keuangan](https://ejournal.uniks.ac.id/index.php/JTOS/article/view/5583/3938).

### I-3 · Rupiah Stress Radar
- **Apa:** mendeteksi rezim rupiah (**tenang / tertekan / gejolak**) dan memberi forecast berupa
  distribusi 1–30 hari. Contoh tampilan: *"Peluang tembus Rp 19.000 dalam 30 hari: 23%"*.
- **Data:** 5.339 baris kurs harian **yang sudah ada**, ditambah JISDOR, BI-Rate, harga minyak.
- **Model:** HMM / Markov-switching untuk rezim; LightGBM quantile, N-BEATS, atau TFT yang kamu latih;
  **conformal prediction (EnbPI)** supaya intervalnya benar-benar terkalibrasi.
- **Pembanding wajib:** model foundation zero-shot (Chronos-2 / TimesFM). Benchmark 2026 menunjukkan
  Chronos-2 dengan kovariat mengalahkan XGBoost yang sudah di-tune ±23% di data energi. Kalau model
  kamu kalah, laporkan, karena itu temuan yang jujur dan tetap bernilai portfolio.
- **Jujur:** kurs mendekati random walk. Kemenangannya bukan di tebakan titik, tapi di **kalibrasi
  interval dan deteksi rezim**. Wajib ada disclaimer "bukan saran investasi".
- **Referensi:** [MAPIE time series](https://mapie.readthedocs.io/en/v0.8.1/examples_regression/4-tutorials/plot_ts-tutorial.html),
  [EnbPI (ICML 2021)](https://proceedings.mlr.press/v139/xu21h/xu21h.pdf),
  [Chronos](https://github.com/amazon-science/chronos-forecasting),
  [TSFM vs gradient boosting](https://arxiv.org/html/2507.08858v1),
  [FETS benchmark summary](https://www.tigerdata.com/learn/foundation-models-predictive-maintenance).

### I-4 · Peta Rambatan Harga (spatio-temporal GNN)
- **Apa:** peta animasi yang menunjukkan lonjakan harga (mis. cabai rawit) di satu kota **merambat ke
  kota lain**, plus prediksi harga 7–14 hari per kota. Ini ide yang paling visual.
- **Data:** PIHPS, 170 kota × banyak komoditas, harian.
- **Model:** graf (node = kota; edge = jarak, jalur darat/laut, pulau yang sama), STGNN
  (A3T-GCN / Graph WaveNet via PyTorch Geometric Temporal). Baseline: satu LightGBM global untuk
  semua kota.
- **Treatment custom:** desain graf sendiri (edge statis vs dipelajari), analisis "kota mana yang
  memimpin" lewat bobot atensi atau uji Granger.
- **Komputasi:** 170 node itu kecil, CPU atau GPU gratis Colab cukup.
- **Referensi:** [STGNN untuk harga tanaman (Sci. Reports)](https://www.nature.com/articles/s41598-026-77114-3_reference.pdf),
  [Pengantar temporal GNN](https://medium.com/data-reply-it-datatech/spatio-temporal-forecasting-using-temporal-graph-neural-networks-f27a8b326e5c).

### I-5 · Indeks Sentimen Berita Ekonomi
- **Apa:** indeks harian dari berita ekonomi berbahasa Indonesia, lalu diuji apakah benar membantu
  memprediksi kurs/inflasi (uji Granger, tambahan akurasi di I-1/I-3).
- **Data:** arsip Google News RSS (mulai dikumpulkan sekarang). Untuk histori, GDELT adalah kandidat
  **[belum dicek]**.
- **Model:** fine-tune IndoBERT untuk topik + sentimen domain ekonomi dengan label buatanmu.
- **Referensi:** [IndoBERT-Sentiment (arXiv 2026)](https://arxiv.org/html/2604.07057v1),
  [Sentimen media & ekspektasi inflasi](https://www.sciencedirect.com/science/article/abs/pii/S0261560622000298).

### I-6 · Simulator Kebijakan (causal inference)
- **Apa:** *"Berapa inflasi Kota X seandainya BBM tidak naik pada Sept 2022?"* dan *"Respons inflasi jika
  BI-Rate naik 25 bps"*.
- **Masalah yang harus dipecahkan:** kenaikan BBM berlaku serentak nasional, jadi tidak ada kota
  "kontrol" untuk synthetic control klasik. Opsinya: Bayesian structural time series (CausalImpact)
  dengan kovariat yang tidak terdampak, atau **dose-response DiD** (kota dengan porsi transportasi
  tinggi vs rendah di keranjang IHK-nya). Untuk BI-Rate: local projections.
- **Referensi:** [SMERU: efek kenaikan BBM 2022](https://smeru.or.id/en/publication/estimating-effect-fuel-price-increase-poverty-and-inequality-evidence-fuel-subsidy),
  [Synthetic control dengan data satelit di Indonesia](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6301209).

### I-7 · Paradoks SMK
- **Apa:** dasbor kamu sudah menunjukkan lulusan SMK punya pengangguran tertinggi. Ide ini membangun
  **indeks ketidakcocokan skill**: skill yang diminta lowongan vs kompetensi jurusan SMK.
- **Model:** token classification (NER) IndoBERT untuk ekstraksi skill, lalu embedding matching
  lowongan ↔ jurusan.
- **Narasi menarik:** studi 2024 menemukan lulusan SMK justru **lebih cepat** dapat kerja pertama
  dibanding SMA, sehingga hipotesis "link and match" diperdebatkan. Portfolio kamu bisa mengujinya.
- **Risiko:** scraping portal lowongan harus patuh ToS; microdata Sakernas berbayar.
- **Referensi:** [Springer 2024](https://link.springer.com/article/10.1186/s40461-024-00160-6),
  [WEF](https://initiatives.weforum.org/future-of-jobs-initiative/case-study-details/indonesia%E2%80%99s-green-jobs-initiative-and-vocational-training/aJYTG0000000Psr4AE),
  [OECD 2020](https://www.oecd.org/content/dam/oecd/en/publications/reports/2020/10/employment-and-skills-strategies-in-indonesia_98382e3a/dc9f0c7c-en.pdf).

### I-8 · Ekonomi dari Luar Angkasa
- **Apa:** citra cahaya malam VIIRS bulanan → estimasi PDB kabupaten/kota (PDRB BPS hanya tahunan),
  sehingga ada "nowcast ekonomi daerah" bulanan.
- **Model:** CNN pada tile citra (transfer learning) atau gradient boosting pada statistik radiance.
- **Risiko:** paling berat (data geospasial besar, GPU). Cocok sebagai stretch goal.
- **Referensi:** [VoxDev: dataset night lights baru](https://voxdev.org/topic/methods-measurement/improved-nighttime-lights-dataset-development-research),
  [Stanford CS230: CNN pada night lights](http://cs230.stanford.edu/projects_fall_2021/reports/103144717.pdf),
  [World Bank: Nighttime Lights Revisited](https://openknowledge.worldbank.org/server/api/core/bitstreams/c2ee7772-906b-590d-b8c2-c3626439f4ef/content).

---

## 3. Ide Data Engineering (fondasi)

### D-1 · Mesin Waktu Data (bitemporal / vintage)
- **Masalah sekarang:** pipeline melakukan `upsert` (lihat `app/api/cron/update/route.ts`: bagian
  `update: { value: ... }`), jadi angka lama **tertimpa** saat sumber merevisi. Database hanya tahu
  versi terbaru, tidak tahu "apa yang diketahui pada tanggal X".
- **Analogi:** sekarang database kita seperti halaman Wikipedia (selalu versi terkini). D-1 mengubahnya
  jadi seperti **arsip koran** atau **git untuk data**: setiap versi disimpan beserta tanggalnya.
- **Contoh (angka karangan, hanya ilustrasi):**

  | period | value | known_from | known_until |
  |---|---|---|---|
  | PDB 2024 | 5,05% | 2025-02-05 | 2025-08-05 |
  | PDB 2024 | 5,03% | 2025-08-05 | *(masih berlaku)* |

  - "Nilai terbaru" → baris yang `known_until`-nya kosong (5,03%).
  - "Nilai **per 1 Mei 2025**" → baris yang berlaku pada tanggal itu (5,05%).
- **Kenapa penting untuk ML:** saat backtest "seberapa akurat model menebak inflasi Maret 2024", model
  hanya boleh melihat data yang **sudah diketahui pada Maret 2024**. Kalau database hanya menyimpan
  angka hasil revisi, model "mengintip masa depan" (*look-ahead bias*) dan akurasinya terlihat lebih
  bagus daripada kenyataan. Ini kesalahan klasik yang dicari reviewer portfolio ML.
- **Revisi memang terjadi di data Indonesia:** arsip PIHPS di atas sampai menyediakan log revisi harga.
- **Bonus:** halaman "Riwayat revisi data", dan Prediction Ledger (D-4) memakai skema yang sama untuk
  menyimpan prediksi.
- **Catatan jujur:** versi yang akurat hanya terekam **sejak hari kita mulai menyimpan**. Untuk histori
  lama, tanggal rilis hanya bisa diperkirakan dari kalender rilis BPS. Ini alasan D-1 sebaiknya
  dibangun paling awal.
- **Referensi:** [ALFRED St. Louis Fed](https://alfred.stlouisfed.org/),
  [Philly Fed Real-Time Data Set](https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/real-time-data-set-for-macroeconomists),
  [Koenig: "Use and Abuse of Real-Time Data"](https://www.dallasfed.org/~/media/documents/research/papers/2000/wp0004.pdf).

### D-2 · Lakehouse + orkestrasi berbasis aset
- **Bronze:** respons mentah apa adanya (JSON/CSV/Parquet), immutable, di object storage.
- **Silver:** dibersihkan, bertipe, dideduplikasi (DuckDB + Parquet).
- **Gold:** fitur dan mart siap pakai, lalu disalin ke Postgres sebagai *serving layer* Next.js.
- **Orkestrasi:** Dagster (aset, lineage graph, partisi harian/bulanan, backfill); transformasi dengan
  dbt-duckdb; uji kualitas (dbt tests / Great Expectations); *data contract* per sumber; SLA kesegaran;
  CI di GitHub Actions.
- **Tampil di situs:** halaman `/pipeline` berisi kesegaran tiap sumber, run terakhir, jumlah baris,
  dan status uji kualitas.
- **Inspirasi:** repo harga-pangan di atas memakai pola serupa (DuckDB, Parquet, GitHub Actions,
  log revisi). Bedakan dirimu dengan bitemporal (D-1) dan lapisan ML.

### D-3 · Feature store + MLOps loop
- Tabel fitur *point-in-time correct*, MLflow (tracking + model registry), retraining terjadwal,
  monitoring drift (Evidently), dan *model card* untuk tiap model.

### D-4 · Prediction Ledger (benang merah semua ide)
- Setiap prediksi disimpan **immutable**: waktu, versi model, hash. Setelah angka resmi rilis, prediksi
  otomatis dinilai.
- Halaman **leaderboard publik**: model kamu vs naive vs Chronos-2 vs konsensus.
- Opsional: hash harian di-commit ke git sehingga terbukti tidak bisa diubah belakangan.
- **Kenapa "wow":** portfolio berubah dari *"saya pernah melatih model"* menjadi *"ini rekam jejak
  prediksi saya secara live selama N bulan"*.

---

## 4. Arsitektur: 3 Opsi

| Opsi | Bentuk | Plus | Minus |
|---|---|---|---|
| **A (rekomendasi)** | Pipeline Python batch (Dagster + DuckDB + training) menulis hasil ke Postgres; Next.js hanya membaca | Sederhana, murah, situs tetap cepat; pemisahan DE/ML/web jelas | Prediksi tidak interaktif (diperbarui per jadwal) |
| B | A + model kecil diekspor ke ONNX dan dijalankan **di browser** (ONNX Runtime Web) | Simulator "what-if" interaktif (I-6) tanpa server | Hanya untuk model kecil |
| C | Semua di TypeScript | Satu bahasa | Ekosistem ML lemah; tidak meyakinkan untuk portfolio ML |

Mulai dari **A**, tambahkan B saat membangun I-6. Server inferensi Python (FastAPI) tidak dipilih
karena tidak ada hosting gratis yang selalu hidup (lihat K-2).

```mermaid
flowchart LR
  SRC[PIHPS · BPS · BI · JISDOR · Trends · Berita] --> BR[(Bronze<br/>raw, immutable)]
  BR --> SV[(Silver<br/>DuckDB/Parquet)]
  SV --> GD[(Gold<br/>fitur + mart)]
  GD --> TR[Training + backtest<br/>MLflow]
  TR --> LG[(Prediction Ledger)]
  GD --> PG[(Postgres serving)]
  LG --> PG
  PG --> WEB[Next.js Indonesia360]
```

---

## 5. Rekomendasi Paket Portfolio

Satu fondasi data dipakai semua model, sehingga ceritanya utuh:

1. **Fondasi DE:** D-1 + D-2 dengan PIHPS, IHK bulanan BPS, JISDOR, BI-Rate, dan arsip berita.
2. **Flagship ML #1:** I-1 Inflasi Hari Ini + D-4 Prediction Ledger (time series, mixed-frequency).
3. **Flagship ML #2:** I-2 Hawk-o-meter (fine-tuning deep learning NLP).
4. **Stretch "wow":** I-4 Peta Rambatan Harga, atau I-3 Rupiah Stress Radar.

Kombinasi ini menunjukkan: data engineering, ML klasik, deep learning NLP, MLOps, dan hasilnya
terlihat langsung sebagai fitur di dasbor.

---

## 6. Risiko & Hal yang Harus Jujur

- **Sampel kecil:** IHK bulanan sejak 2018 hanya ±100 titik; keputusan RDG ±120. Pakai model
  sederhana, baseline kuat, dan laporkan ketidakpastian.
- **Kebocoran data:** tanpa D-1, backtest bisa memakai angka hasil revisi yang dulu belum diketahui.
- **Foundation model bisa menang:** laporkan apa adanya. Nilai tambahmu ada di fitur lokal (Lebaran,
  PIHPS), kalibrasi, dan pipeline.
- **Lisensi & ToS:** cek ketentuan situs BI dan portal lowongan sebelum scraping; verifikasi arsip
  pihak ketiga terhadap sumber resmi.
- **Prediksi finansial:** wajib disclaimer "bukan saran investasi".
- **Komputasi:** IndoBERT-base muat di GPU gratis (Colab/Kaggle); GNN 170 node cukup CPU;
  night lights butuh GPU dan storage lebih besar.
- **Hosting Python:** Vercel tidak cocok untuk job Python panjang. Jalur gratisnya GitHub Actions
  terjadwal (lihat K-2 dan K-3 di §7).

---

## 7. Bisakah Semua Diimplementasikan Gratis?

**Bisa, semuanya punya jalur gratis, tapi tidak sekaligus.** Ada 12 bagian yang saling bergantung,
jadi dipecah menjadi sub-proyek yang dikerjakan berurutan. Masing-masing punya desain → rencana →
implementasi sendiri.

### 7.1 Stack gratis (batas dicek 12 Des 2026)

| Kebutuhan | Pilihan gratis | Batas penting |
|---|---|---|
| Hosting web | Vercel Hobby | Hanya non-komersial. Cron bawaan dibatasi (dokumen resmi: minimal sekali sehari) |
| DB untuk situs | Neon Free | **1 GB/proyek**, 100 CU-jam/bulan, 5 GB transfer/bulan |
| Data lake (Parquet) | **Dataset privat Hugging Face** (diputuskan di `PLAN.md` ADR-03) | Gratis s.d. 100 GB privat; dataset turunan bisa dipublikasikan setelah lisensi dicek |
| Query engine | DuckDB (jalan di CI/lokal) | Open source |
| Orkestrasi | Dagster OSS, dijalankan oleh GitHub Actions | Runner standar **gratis tanpa batas di repo publik**; repo privat dapat kuota menit terbatas |
| Transformasi + uji kualitas | dbt-core + dbt-duckdb | Open source |
| Training GPU | Kaggle (±30 jam GPU/minggu), Colab gratis (kuota tidak dijamin) | Cukup untuk IndoBERT-base dan GNN 170 node |
| Simpan model | Hugging Face Hub (model publik) + MLflow lokal | — |
| Inferensi interaktif | **ONNX Runtime Web / transformers.js di browser** | Model harus kecil. Ini pengganti server Python berbayar |
| Data satelit (I-8) | Google Earth Engine (non-komersial) | Perlu registrasi **[belum dicek detail]** |

### 7.2 Kendala

| # | Kendala | Dampak | Jalan keluar |
|---|---|---|---|
| K-1 | Neon gratis hanya 1 GB | Data PIHPS 17 juta baris tidak muat | Data mentah & besar disimpan sebagai Parquet (DuckDB); Neon hanya menyimpan hasil agregat & prediksi |
| K-2 | Tidak ada server Python gratis yang selalu hidup (Hugging Face Spaces Docker/Gradio sekarang perlu paket berbayar) | Model tidak bisa dipanggil real-time dari server | Prediksi dihitung terjadwal (batch) di GitHub Actions; fitur interaktif (simulator I-6) jalan di browser via ONNX |
| K-3 | GitHub Actions gratis tanpa batas hanya untuk repo **publik** | Repo privat bisa kehabisan menit | Jadikan repo publik (bagus untuk portfolio). Sebelumnya pastikan riwayat git bebas secret. Catatan: workflow terjadwal di repo publik dimatikan otomatis setelah 60 hari tanpa aktivitas |
| K-4 | GPU gratis terbatas & tidak dijamin | Training besar bisa terhambat | Training dilakukan sesekali (offline) di Kaggle, inferensi rutin di CPU |
| K-5 | Akses data | Google Trends tidak punya API gratis yang stabil; scraping portal lowongan dan situs BI perlu dicek ToS-nya; microdata Sakernas berbayar; arsip PIHPS pihak ketiga perlu diverifikasi | Pakai tabel agregat BPS yang gratis; unduh manual bila perlu; cek ToS sebelum scraping |
| K-6 | Waktu tidak bisa dibeli | Arsip berita dan rekam jejak Ledger butuh berbulan-bulan untuk bernilai | **Mulai mengarsipkan sejak sub-proyek pertama**, walau modelnya belum ada |
| K-7 | Pelabelan manual | I-2, I-5, I-7 butuh ribuan label buatanmu | Active learning; mulai dari sampel kecil |
| K-8 | Dua bahasa (TypeScript + Python) | Struktur repo lebih rumit | Monorepo: aplikasi Next.js tetap di root, pipeline Python di folder terpisah |
| K-9 | Masalah metodologi | I-6 tidak punya kota kontrol (BBM naik serentak); I-8 berat | Ditandai sebagai sub-proyek akhir |

### 7.3 Urutan sub-proyek

| # | Sub-proyek | Isi | Ukuran | Kenapa di urutan ini |
|---|---|---|---|---|
| 0 | Beres-beres | Backlog B-01–B-11 di `PLAN.md` (cron rusak, lint, seed, kode mati) | S | Fondasi web harus sehat dulu |
| 1 | **Fondasi data** | D-1 + D-2, ingest PIHPS, IHK bulanan BPS, JISDOR, BI-Rate + siaran pers, **mulai arsip berita** | L | Semua model bergantung padanya; arsip harus mulai secepatnya (K-6) |
| 2 | **Ledger + MLOps** | D-3 + D-4, halaman leaderboard | M | Setiap model yang "live" perlu dicatat & dinilai |
| 3 | I-3 Rupiah Stress Radar | Model pertama | M | Datanya sudah ada; menguji alur end-to-end dengan cepat |
| 4 | I-1 Inflasi Hari Ini | Flagship time series | L | Butuh data dari sub-proyek 1 |
| 5 | I-2 Hawk-o-meter | Flagship NLP | L | Butuh siaran pers + pelabelan |
| 6 | I-5 Sentimen berita | NLP + uji prediktif | M | Butuh arsip berita beberapa bulan |
| 7 | I-4 Peta Rambatan Harga | GNN | L | Memakai data PIHPS yang sama |
| 8 | I-6 Simulator Kebijakan | Kausal + ONNX di browser | M | Metodologinya paling rumit |
| 9 | I-7 Paradoks SMK | NLP lowongan | L | Risiko data/ToS tertinggi |
| 10 | I-8 Night lights | Computer vision | L | Paling berat |

---

## 8. Pertanyaan Terbuka [REVIEW]

1. Fokus utama: **ML engineer**, **data engineer**, atau seimbang?
2. Akses komputasi: GPU lokal, Colab/Kaggle, atau cloud?
3. Boleh repo ini dijadikan publik (syarat GitHub Actions gratis tanpa batas, lihat K-3)?
4. Ide mana yang paling membuatmu semangat? Tambahkan idemu sendiri di sini.
