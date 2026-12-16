# Indonesia360: Dasar Teori Development (v0.1)

> Dokumen ini adalah **pedoman teori** pendamping [`PLAN.md`](PLAN.md). Setiap sub-proyek (SP) dan
> setiap model wajib merujuk bagian yang relevan di sini (aturan di §1). Tujuannya: setiap keputusan
> teknis punya dasar teori yang bisa dijelaskan, bukan sekadar "pakai library X".
>
> Fondasi: mata kuliah **Aljabar Linear**, **Teori Vektor & Matriks**, **Teknologi Basis Data**,
> **Rekayasa Data**, **Kecerdasan Buatan**, ditambah **Statistik Deret Waktu** (§7) sebagai materi
> yang perlu dipelajari mandiri karena belum tercakup kuliah.
>
> Riwayat: v0.1 (14 Des 2026) versi awal.

---

## Daftar Isi

1. [Aturan Pemakaian](#1-aturan-pemakaian)
2. [Peta Mata Kuliah ke Proyek](#2-peta-mata-kuliah-ke-proyek)
3. [Aljabar Linear & Vektor-Matriks (LA)](#3-aljabar-linear--vektor-matriks-la)
4. [Teknologi Basis Data (DB)](#4-teknologi-basis-data-db)
5. [Rekayasa Data (DE)](#5-rekayasa-data-de)
6. [Kecerdasan Buatan (AI)](#6-kecerdasan-buatan-ai)
7. [Statistik Deret Waktu (TS)](#7-statistik-deret-waktu-ts)
8. [Hitungan yang Diimplementasikan Sendiri (H)](#8-hitungan-yang-diimplementasikan-sendiri-h)
9. [Checklist Teori per Sub-Proyek](#9-checklist-teori-per-sub-proyek)
10. [Referensi](#10-referensi)

Notasi: vektor huruf kecil (`x`, `w`), matriks huruf besar (`X`, `A`), `ᵀ` transpos, `⊙` perkalian
elemen, `σ(·)` sigmoid, `‖·‖` norma Euclid. Rumus ditulis teks biasa agar terbaca di terminal & GitHub.

---

## 1. Aturan Pemakaian

| ID | Aturan |
|---|---|
| T-01 | Desain singkat setiap SP (langkah pertama di `PLAN.md` §9) memuat bagian **"Dasar teori"** berisi ID dari dokumen ini (mis. `LA-4, H-3, TS-2`) dan alasan singkat pemakaiannya. |
| T-02 | Setiap model card (`PLAN.md` §7.6) memuat bagian **"Dasar teori & asumsi"**: rumus inti, asumsi yang dipakai, dan **bagaimana asumsi itu diuji** (mis. stasioneritas diuji ADF, kalibrasi diuji coverage). |
| T-03 | Setiap rumus di §8 yang diimplementasikan sendiri wajib punya **unit test yang membuktikan kebenarannya** (kolom "Uji kebenaran" di §8), bukan hanya tes "jalan tanpa error". |
| T-04 | Stabilitas numerik adalah bagian dari teori: tidak membalik matriks secara eksplisit (LA-2), memakai log-space untuk peluang (AI-2), `float64` di Python dan Rust (NFR-17). |
| T-05 | Semua transformasi yang "belajar dari data" (scaler, PCA, bobot, kuantil conformal) di-fit **ulang di setiap fold backtest** memakai data `as_of(t)` saja (NFR-12). |
| T-06 | Bila teori dan hasil empiris bertentangan (mis. model teoritis lebih bagus kalah dari naive), **hasil empiris yang dilaporkan**, dan pertentangannya ditulis di model card (ADR-10). |
| T-07 | Dokumen ini diperbarui setiap kali SP memakai teori baru yang belum tercantum. |

---

## 2. Peta Mata Kuliah ke Proyek

| Mata kuliah | Sub-proyek utama | Konsep yang paling terpakai |
|---|---|---|
| Aljabar Linear, Vektor & Matriks | SP-3, SP-5, SP-6, SP-8, SP-9 | Hasil kali titik, SVD/QR, eigen, rantai Markov, matriks graf, attention |
| Teknologi Basis Data | SP-0, SP-1, SP-2 | Transaksi/ACID, constraint, query temporal, window function, kontrol akses, konkurensi |
| Rekayasa Data | SP-1, SP-2 | Medallion, idempotensi, kontrak & kualitas data, DAG, lineage, backfill |
| Kecerdasan Buatan | SP-2 s.d. SP-10 | Fungsi loss, inferensi probabilistik, DP (Viterbi), EM, active learning, kalibrasi |
| Statistik Deret Waktu (mandiri) | SP-2, SP-3, SP-5, SP-7, SP-9 | Stasioneritas, autokorelasi, ARIMA/ETS/GARCH, uji DM, bootstrap blok, Granger |

---

## 3. Aljabar Linear & Vektor-Matriks (LA)

### LA-1 · Agregasi berbobot sebagai hasil kali titik
**Dipakai:** SP-5 (nowcast inflasi), SP-8 (agregat provinsi).

```
π_t ≈ w · Δlog p_t = Σ_k w_k · (log p_k,t − log p_k,t−1)
```
- `w` = vektor bobot IHK per komoditas (dari diagram timbang BPS), `Σ w_k = 1`.
- `Δlog p_t` = vektor perubahan log harga PIHPS. Log dipakai karena perubahan log ≈ persentase dan
  bisa dijumlahkan antar periode.
- Momentum dalam bulan: `m_t = mean(log p, hari tersedia bulan ini) − mean(log p, bulan lalu)`.
- **Asumsi:** bobot tetap dalam satu tahun dasar IHK; PIHPS (pasar tradisional) mewakili harga IHK.
  Keduanya ditulis sebagai keterbatasan di model card.

### LA-2 · Regresi linear & ridge yang stabil secara numerik
**Dipakai:** SP-5 (MIDAS, baseline), SP-6 tahap 2, SP-9, baseline logit §7.3.

```
OLS:    β = argmin ‖y − Xβ‖²          → solusi via QR: X = QR, Rβ = Qᵀy
Ridge:  β = (XᵀX + λI)⁻¹ Xᵀy
Via SVD tipis X = UΣVᵀ:   β = V · diag( σ_i / (σ_i² + λ) ) · Uᵀy
```
- **Jangan menghitung `(XᵀX)⁻¹` secara eksplisit**: condition number `XᵀX` adalah kuadrat condition
  number `X`, sehingga galat pembulatan membesar. Pakai QR/SVD (`np.linalg.lstsq`, scikit-learn).
- Fitur distandarisasi dulu (mean 0, varians 1) agar penalti λ adil antar fitur; intersep tidak
  dipenalti (data di-center).
- λ dipilih dengan rolling-origin CV (§7.2 PLAN), bukan K-fold acak.
- **Alasan teoritis untuk proyek ini:** sampel kecil (IHK ±100, RDG ±120) → varians estimator tinggi;
  ridge menukar sedikit bias dengan varians jauh lebih kecil (bias-variance, AI-5).

### LA-3 · Condition number untuk mendeteksi multikolinearitas
```
κ(X) = σ_max / σ_min        (dari SVD X yang sudah distandarisasi)
```
- Fitur makro (BI-Rate, kurs, inflasi, Fed rate) saling berkorelasi. Pedoman kasar: κ > 30 menandakan
  multikolinearitas yang perlu ditangani (naikkan λ, buang fitur, atau pakai faktor LA-4).
- Dicatat di MLflow untuk setiap run model linear.

### LA-4 · PCA / SVD untuk faktor harga
**Dipakai:** SP-5 (dynamic factor), SP-8 (analisis), SP-7 (reduksi dimensi embedding bila perlu).

```
X (T × N), kolom distandarisasi;  X = UΣVᵀ
Faktor:      F_k = U_k Σ_k   (T × k)
Loading:     V_k             (N × k)  → komoditas/kota mana yang membentuk faktor
Varians terjelaskan komponen i = σ_i² / Σ_j σ_j²
```
- `N` = kota × komoditas PIHPS. Faktor pertama biasanya "harga pangan umum", berikutnya sering
  komoditas bergejolak (cabai, bawang).
- k dipilih dari varians terjelaskan kumulatif (mis. ≥ 80%) **di dalam fold training**.
- ⚠️ T-05: mean, std, dan `V_k` di-fit hanya dari data training fold. Fold uji diproyeksikan dengan
  `F = X_uji V_k`.
- Data hilang (kota tidak lapor): imputasi dulu (forward-fill terbatas) atau PCA iteratif; caranya
  dicatat di model card.

### LA-5 · Rantai Markov & matriks transisi HMM
**Dipakai:** SP-3 (rezim rupiah), SP-4 (implementasi Rust).

```
A_ij = P(s_t = j | s_{t−1} = i),   setiap baris A berjumlah 1 (matriks stokastik)
Peluang rezim h hari ke depan:      π_{t+h} = π_t · A^h
Distribusi stasioner:               π A = π,  Σ π_i = 1
                                    → eigenvector kiri A (= eigenvector Aᵀ) dengan eigenvalue 1
Durasi rata-rata rezim i:           E[D_i] = 1 / (1 − A_ii)    (durasi berdistribusi geometrik)
```
- Ketiga besaran ditampilkan di UI F-19 dan model card ("rezim gejolak rata-rata bertahan X hari").
- **Asumsi yang perlu diperiksa:** sifat Markov orde 1 dan durasi geometrik. Bandingkan durasi rezim
  empiris (dari Viterbi) dengan `1/(1 − A_ii)`; bila jauh berbeda, catat sebagai keterbatasan.

### LA-6 · Matriks graf untuk GNN
**Dipakai:** SP-8.

```
Adjacency:   A_ij = exp(−d_ij² / s²)  bila d_ij < ambang, selain itu 0   (d = jarak kota)
Normalisasi: Â = D̃^(−1/2) (A + I) D̃^(−1/2),   D̃_ii = Σ_j (A + I)_ij
Layer GCN:   H^(l+1) = σ( Â H^(l) W^(l) )
Laplacian:   L = I − D^(−1/2) A D^(−1/2)   → eigenvalue kecil = pola harga yang "halus" antar kota
```
- `+ I` (self-loop) agar node tetap memakai fiturnya sendiri; normalisasi simetris menjaga skala
  fitur tidak meledak di node berderajat tinggi.
- Desain `A` (jarak, satu pulau, jalur laut, atau dipelajari) adalah eksperimen utama SP-8 dan
  setiap varian dibandingkan di backtest.

### LA-7 · Attention, embedding, dan kemiripan
**Dipakai:** SP-6, SP-7 (IndoBERT), SP-10 (matching lowongan ↔ jurusan).

```
Attention(Q, K, V) = softmax( Q Kᵀ / √d_k ) V
Cosine similarity:  cos(a, b) = a · b / (‖a‖ ‖b‖)
```
- `√d_k` menjaga varians skor `QKᵀ` tetap ~1 sehingga softmax tidak jenuh.
- Untuk SP-10, embedding dinormalisasi ke norma 1 sehingga cosine = hasil kali titik dan matching
  massal = satu perkalian matriks `E_lowongan · E_jurusanᵀ`.

### LA-8 · Desain regresi kausal
**Dipakai:** SP-9.

```
Dose-response DiD:   y_ct = α_c + λ_t + β · (dose_c × post_t) + ε_ct
                     dose_c = porsi transportasi di keranjang IHK kota c
Local projections:   y_{t+h} − y_{t−1} = α_h + β_h · shock_t + γ_hᵀ z_t + ε_{t+h},   h = 0..H
                     β_h = respons impuls pada horizon h
```
- Keduanya regresi linear dengan matriks desain berisi dummy (efek tetap kota `α_c`, waktu `λ_t`);
  solusinya kembali ke LA-2.
- Error baku: cluster per kota (DiD) dan HAC/Newey-West (LP) karena residual berkorelasi.

---

## 4. Teknologi Basis Data (DB)

### DB-1 · Model bitemporal sebagai relasi temporal
**Dipakai:** SP-1 (`PLAN.md` §6.3).

- Dua sumbu waktu: **waktu valid** (`period_start`, `period_end`: periode ekonomi yang diukur) dan
  **waktu transaksi/pengetahuan** (`known_from`, `known_until`: kapan nilai itu diketahui).
- Interval setengah terbuka `[known_from, known_until)` agar versi berurutan tidak tumpang tindih
  dan tidak berlubang.
- **Invariant** untuk setiap `(series_id, period_start)`:
  1. Paling banyak satu baris dengan `known_until IS NULL`.
  2. Interval tidak tumpang tindih dan bersambung:
     ```sql
     -- uji: harus mengembalikan 0 baris
     SELECT * FROM (
       SELECT known_until,
              LEAD(known_from) OVER (PARTITION BY series_id, period_start ORDER BY known_from) AS nxt
       FROM observations
     ) WHERE nxt IS NOT NULL AND (known_until IS NULL OR nxt <> known_until);
     ```
     Syarat `known_until IS NULL` wajib ada: versi yang masih terbuka tapi sudah diikuti versi lain
     juga pelanggaran. Tanpa syarat itu baris tersebut lolos, karena di SQL `nxt <> NULL` bernilai
     `NULL` (tidak diketahui), bukan `TRUE`. Diuji di `pipeline/tests/test_invariants.py`.
- Di Postgres (tabel `ObservationRevision`), invariant 2 bisa dipaksa dengan exclusion constraint
  `EXCLUDE USING gist (series_id WITH =, period_start WITH =, tstzrange(known_from, known_until) WITH &&)`
  (butuh ekstensi `btree_gist`). DuckDB tidak punya constraint ini, jadi di Silver ia menjadi uji.

### DB-2 · Atomisitas merge SCD2
- "Tutup versi lama" dan "sisipkan versi baru" adalah **satu transaksi**: keduanya terjadi atau
  tidak sama sekali (atomicity). Jika hanya penutupan yang terjadi, seri itu kehilangan nilai terkini.
- Di lake Parquet: tulis hasil merge ke file sementara → validasi invariant DB-1 → rename/commit.
  Commit HF dataset berperan sebagai titik commit transaksi (ID snapshot).

### DB-3 · Query point-in-time (`as_of`) dan ASOF JOIN
**Dipakai:** SP-2 (pembangun fitur), semua model.

```sql
-- 1) pengetahuan pada waktu t (sumbu transaksi)
CREATE TEMP VIEW obs_t AS
SELECT * FROM observations
WHERE known_from <= :t AND (known_until IS NULL OR known_until > :t);

-- 2) nilai terakhir yang tersedia sebelum titik prediksi (sumbu valid), DuckDB ASOF JOIN
SELECT g.issue_date, o.value
FROM grid g
ASOF JOIN obs_t o ON o.series_id = g.series_id AND g.issue_date >= o.period_end;
```
- Langkah 1 mencegah memakai **angka revisi** yang belum diketahui; langkah 2 mencegah memakai
  **periode** yang belum terjadi. Keduanya diperlukan agar bebas look-ahead (NFR-12).
- **Seri kejadian** (mis. BI-Rate, satu baris per keputusan RDG) adalah fungsi tangga: nilainya
  berlaku sampai keputusan berikutnya. ASOF JOIN mengisi hari di antaranya dengan keputusan terakhir
  yang sudah diketahui; interpolasi linear tidak boleh dipakai karena memakai keputusan masa depan.

### DB-4 · Window function untuk fitur
```sql
LAG(value, 1)  OVER w                                   -- nilai kemarin
AVG(value)     OVER (w ROWS BETWEEN 29 PRECEDING AND CURRENT ROW)   -- rata-rata 30 hari
STDDEV(ret)    OVER (w ROWS BETWEEN 19 PRECEDING AND CURRENT ROW)   -- volatilitas 20 hari
WINDOW w AS (PARTITION BY series_id ORDER BY period_start)
```
- Fitur dihitung di dbt (Gold) sehingga sama persis untuk training dan inferensi Rust (parity).
- Jendela memakai `ROWS` (jumlah observasi) atau `RANGE` (rentang tanggal) secara sadar: hari libur
  membuat keduanya berbeda.

### DB-5 · Normalisasi vs denormalisasi
- **Silver** dinormalisasi (katalog `series` + `observations`): satu fakta disimpan sekali, revisi
  mudah dilacak.
- **Gold** boleh denormalisasi (tabel fitur lebar / star schema) demi kecepatan baca; selalu bisa
  dibangun ulang dari Silver.
- **Serving (Neon)** hanya subset Gold; estimasi ukuran = `jumlah baris × lebar baris` dicek sebelum
  menambah tabel (anggaran 500 MB, NFR-14).

### DB-6 · Kontrol akses & append-only
```sql
GRANT SELECT ON ALL TABLES IN SCHEMA public TO web_reader;
GRANT SELECT, INSERT ON "Forecast" TO pipeline_writer;
REVOKE UPDATE, DELETE, TRUNCATE ON "Forecast" FROM pipeline_writer;
```
- Prinsip least privilege (NFR-06). Append-only dijamin oleh hak akses, tidak hanya oleh kode.

### DB-7 · Konkurensi & hash chain Ledger
```
payloadHash_n = SHA-256( serialisasi_kanonik(baris_n) )
prevHash_n    = payloadHash_{n−1}
```
- Dua penulis bersamaan bisa membaca head yang sama → rantai bercabang. Penulisan diserialisasi:
  satu job penulis, ditambah `pg_advisory_xact_lock` atau `SELECT ... FOR UPDATE` pada baris head.
- **Serialisasi kanonik** (urutan kunci tetap, format angka tetap, UTC ISO-8601) wajib sama di Python
  dan Rust, kalau tidak hash berbeda walau isinya sama.

### DB-8 · Tata letak fisik & pruning
- Parquet diurutkan `series_id, period_start`; statistik min/max per row-group membuat DuckDB
  melewati blok yang tidak relevan.
- Penyimpanan kolumnar (Parquet/DuckDB) untuk analitik vs baris (Postgres) untuk serving titik:
  alasan pembagian lake vs Neon di ADR-03.
- Index Neon mengikuti pola query halaman: mis. `(seriesId, targetPeriodStart)` di `Forecast`.
  Diverifikasi dengan `EXPLAIN ANALYZE`.

---

## 5. Rekayasa Data (DE)

### DE-1 · Arsitektur Medallion
Bronze (mentah, immutable) → Silver (bersih, bitemporal) → Gold (fitur, mart). Setiap lapisan bisa
dibangun ulang dari lapisan sebelumnya; hanya Bronze yang tidak tergantikan.

### DE-2 · Idempotensi
- Menjalankan pipeline dua kali untuk input yang sama menghasilkan state yang sama.
- Diwujudkan oleh aturan SCD2 nomor 2 (nilai sama → tidak ada versi baru) dan `run_id`
  deterministik per tanggal.
- **Uji:** jalankan merge dua kali pada fixture yang sama → jumlah baris dan isi identik.

### DE-3 · DAG & orkestrasi
- Aset Dagster membentuk graf berarah tanpa siklus; urutan eksekusi = topological sort.
- Kegagalan satu sumber tidak menghentikan cabang lain (UC-12); hanya aset turunannya yang terlewat.
- Backfill = menjalankan ulang partisi lama; aman karena DE-2.

### DE-4 · Kontrak & dimensi kualitas data
| Dimensi | Uji di `PLAN.md` §6.4 |
|---|---|
| Validity | Skema pandera, rentang nilai |
| Uniqueness | Unik per `(series_id, period_start, known_from)` |
| Completeness | Jumlah kota/komoditas vs median 30 hari |
| Timeliness | Freshness (NFR-15) |
| Consistency | Invariant bitemporal DB-1 |

### DE-5 · Deteksi lonjakan yang robust
Uji "perubahan harian > 5σ" rentan karena harga pangan berekor tebal: outlier ikut membesarkan σ
sehingga outlier lain lolos. Pakai **robust z-score**:
```
z_i = 0.6745 · (x_i − median(x)) / MAD,     MAD = median(|x_i − median(x)|)
```
dihitung pada perubahan log harga dalam jendela 30–90 hari. Ambang tetap 5 (setara 5σ untuk data
normal, karena faktor 0.6745 membuat MAD konsisten dengan σ).

**Bila MAD = 0.** Lebih dari separuh nilai dalam jendela sama dengan median (umum untuk harga yang
jarang berubah), sehingga rumus di atas membagi dengan nol. Cadangannya simpangan absolut rata-rata
terhadap median, dikali √(π/2) ≈ 1,2533:
```
σ̂ = √(π/2) · mean(|x_i − median(x)|)          (bila MAD = 0)
```
Faktor √(π/2) membuatnya konsisten dengan σ untuk data normal, karena E|X − μ| = σ·√(2/π). Ini
modified z-score Iglewicz & Hoaglin dengan cadangan yang juga dipakai IBM SPSS. Bila ukuran cadangan
pun nol (semua nilai sama), skor z = 0 untuk semua titik, dan pada uji lonjakan perubahan apa pun
setelah jendela yang datar ditandai. Diuji di `pipeline/tests/test_robust.py`.

### DE-6 · Lineage & reproducibility
- Baris Silver → `raw_ref` (file Bronze) → respons sumber asli (NFR-09).
- Run training → commit git + `uv.lock` + revisi dataset HF + seed (NFR-11). Tanpa ini hasil
  backtest tidak bisa diverifikasi ulang.

### DE-7 · Point-in-time feature store
Tabel fitur Gold menyimpan `feature_time` dan `known_at`; join ke label memakai DB-3. Inilah yang
membuat fitur training = fitur inferensi (training-serving skew nol).

---

## 6. Kecerdasan Buatan (AI)

### AI-1 · Fungsi loss sesuai tujuan
| Tujuan | Loss | Alasan |
|---|---|---|
| Kuantil τ | Pinball `L_τ` (H-1) | Minimizer-nya adalah kuantil τ dari distribusi bersyarat |
| Median / titik robust | MAE (= 2·L_0.5) | Tahan outlier |
| Mean | MSE | Minimizer-nya mean bersyarat |
| Peluang kelas | Log loss (cross-entropy) | Proper scoring rule: jujur memberi peluang sebenarnya optimal |

Prinsip: **loss training = metrik evaluasi utama** (`PLAN.md` §7.4) sejauh memungkinkan.

### AI-2 · Inferensi probabilistik: HMM
**Dipakai:** SP-3, SP-4.

```
Emisi:     b_j(x_t) = N(x_t; μ_j, σ_j²),   x_t = log(S_t / S_{t−1})   (log-return kurs)
Forward:   log α_t(j) = log b_j(x_t) + logsumexp_i( log α_{t−1}(i) + log A_ij )
Filtering: P(s_t = j | x_1..t) = exp( log α_t(j) − logsumexp_k log α_t(k) )
Viterbi:   δ_t(j) = log b_j(x_t) + max_i( δ_{t−1}(i) + log A_ij )     (dynamic programming)
Training:  Baum-Welch = algoritma EM (E: forward-backward, M: update A, μ, σ)
logsumexp(a) = m + log Σ exp(a_i − m),   m = max(a)
```
- Log-space wajib: perkalian ribuan peluang < 1 akan underflow ke 0 di `float64`.
- **Untuk tampilan harian pakai filtering (forward)**, bukan smoothing (forward-backward): smoothing
  memakai data masa depan sehingga bocor (NFR-12).
- EM hanya menjamin optimum lokal → latih dengan beberapa inisialisasi (seed), ambil log-likelihood
  terbaik; label rezim diurutkan berdasarkan σ_j agar "tenang/tertekan/gejolak" konsisten antar run.

### AI-3 · Klasifikasi teks & keputusan RDG
**Dipakai:** SP-6, SP-7.

```
Kalimat:    p = softmax(W h_[CLS] + b)                    (IndoBERT fine-tune, 3 kelas)
Dokumen:    skor = Σ_s ω_s (p_hawk,s − p_dove,s) / Σ_s ω_s    (ω = bobot topik kalimat)
Keputusan:  P(y ≤ k | x) = σ(θ_k − xᵀβ),  θ_1 < θ_2           (ordered logit: turun < tetap < naik)
```
- Ordered logit dipilih karena label berurutan dan sampel kecil (±120): parameter jauh lebih sedikit
  dari multinomial.

### AI-4 · Active learning
```
H(p) = −Σ_c p_c log p_c          (entropi prediksi)
```
Iterasi: latih model kecil → prediksi kalimat belum berlabel → label manual `n` kalimat dengan
entropi tertinggi → ulangi. Tambahkan sampel acak (mis. 20%) agar distribusi label tidak bias ke
kalimat ambigu.

### AI-5 · Bias-variance & regularisasi untuk data kecil
- Error = bias² + varians + noise. Sampel kecil → varians mendominasi → pilih model sederhana,
  regularisasi (ridge, `min_data_in_leaf` besar & `num_leaves` kecil di LightGBM, early stopping
  berbasis fold waktu).
- Jumlah parameter dibandingkan jumlah observasi dicatat di model card.

### AI-6 · Kalibrasi probabilitas
```
Temperature scaling:  p = softmax(z / T),  T = argmin log loss di data validasi
ECE = Σ_b (n_b / n) · |akurasi_b − kepercayaan_b|        (b = bin kepercayaan)
```
Model terkalibrasi: dari semua prediksi "70% naik", sekitar 70% memang naik. Wajib untuk
probabilitas yang tampil di situs (F-20b).

### AI-7 · Kuantil yang saling silang
Model kuantil yang dilatih terpisah per τ bisa menghasilkan `q90 < q75`. Perbaikan: **rearrangement**
(urutkan ulang nilai kuantil per baris). Dilakukan sebelum ditulis ke Ledger.

---

## 7. Statistik Deret Waktu (TS)

> Belum tercakup mata kuliah; dipelajari mandiri. Bacaan utama: *Forecasting: Principles and
> Practice* (Hyndman & Athanasopoulos, gratis online).

### TS-1 · Stasioneritas & transformasi
- Level kurs/harga tidak stasioner; log-return `r_t = log(S_t/S_{t−1})` dan perubahan bulanan
  mendekati stasioner. Diuji dengan ADF/KPSS dan hasilnya dicatat di model card (T-02).

### TS-2 · Autokorelasi
- ACF/PACF untuk memilih lag fitur dan orde ARIMA.
- Residual model yang baik ≈ white noise (uji Ljung-Box); autokorelasi residual = informasi yang
  belum dipakai.

### TS-3 · Baseline klasik (`PLAN.md` §7.3)
```
Naive:            ŷ_{t+h} = y_t
Seasonal naive:   ŷ_{t+h} = y_{t+h−m}     (m = 12 bulanan)
ARIMA(p,d,q), ETS (statsmodels)
GARCH(1,1):       σ²_t = ω + α ε²_{t−1} + β σ²_{t−1}     (baseline volatilitas kurs, SP-3)
```

### TS-4 · Musiman bergeser (Ramadan/Lebaran)
- Kalender Hijriah bergeser ±11 hari/tahun, jadi seasonal naive 12 bulan meleset. Fitur: jumlah
  hari dalam bulan t yang jatuh di jendela [Lebaran − k, Lebaran + j], dibangun dari tabel tanggal
  Lebaran historis.

### TS-5 · Data campuran frekuensi (MIDAS)
**Dipakai:** SP-5.

```
y_t = β_0 + β_1 Σ_{j=0}^{J} w(j; θ) x_{t−j/m} + ε_t
w(j; θ) = exp(θ_1 j + θ_2 j²) / Σ_i exp(θ_1 i + θ_2 i²)     (exponential Almon)
```
Data harian (PIHPS) menjelaskan target bulanan (IHK) dengan hanya 2 parameter bobot, bukan satu
koefisien per hari; cocok untuk sampel kecil.

### TS-6 · Uji kausalitas Granger
**Dipakai:** SP-7 ("apakah sentimen membantu prediksi?"), SP-8 ("kota pemimpin").
Bandingkan regresi `y_t` pada lag `y` saja vs lag `y` + lag `x` dengan uji F. Granger = daya
prediksi, **bukan** kausalitas sebenarnya; tulis begitu di UI.

---

## 8. Hitungan yang Diimplementasikan Sendiri (H)

Prinsip: library dipakai untuk komputasi berat (LightGBM, IndoBERT, PyTorch Geometric). Yang ditulis
sendiri adalah bagian yang (a) wajib ada di Rust (`PLAN.md` §7.7), (b) menentukan syarat promosi
§7.5, atau (c) kecil tapi menentukan kualitas. Lokasi file adalah rencana.

| ID | Hitungan | Rumus / referensi | Lokasi rencana | Uji kebenaran (T-03) | SP |
|---|---|---|---|---|---|
| H-1 | Pinball, CRPS, coverage | di bawah | `ml/.../common/metrics.py` | Pinball ≥ 0; `L_0.5 = MAE/2`; CRPS distribusi titik (semua kuantil = c) = MAE | SP-2 |
| H-2 | Diebold-Mariano + koreksi HLN | di bawah | `ml/.../common/stats_tests.py` | Forecast identik → DM = 0; simulasi dua model setara → tolak H0 ≈ 5% | SP-2 |
| H-3 | Moving block bootstrap | di bawah | `ml/.../common/stats_tests.py` | Data iid → hasil ≈ bootstrap biasa; seed sama → hasil sama | SP-2 |
| H-4 | Conformal (CQR) + ACI | di bawah | `ml/.../common/conformal.py`, Rust | Data iid sintetis → coverage ≈ 1 − α (±2%) | SP-3, SP-4 |
| H-5 | HMM forward, Viterbi, stasioner, durasi | AI-2, LA-5 | `ml/.../models/rupiah_radar/hmm.py`, `inference/.../hmm.rs` | T kecil: forward = penjumlahan brute-force semua jalur; filtering berjumlah 1; cocok dengan `hmmlearn`; parity Rust ≤ 1e-6 | SP-3, SP-4 |
| H-6 | Peluang melewati ambang | di bawah | `ml/.../common/quantiles.py`, Rust | Monoton terhadap ambang; ambang = q50 → 0,5 | SP-3 |
| H-7 | Rearrangement kuantil | AI-7 | `ml/.../common/quantiles.py`, Rust | Output selalu terurut; input terurut tidak berubah | SP-3 |
| H-8 | Ridge via SVD + condition number | LA-2, LA-3 | `ml/.../common/linear.py` | Sama dengan `sklearn.Ridge` ≤ 1e-8; λ = 0 sama dengan `lstsq` | SP-5 |
| H-9 | Faktor PCA per fold | LA-4 | `ml/.../models/inflation_nowcast/` | Sama dengan `sklearn.PCA`; tidak ada data uji yang ikut fit (tes dengan data bertanda) | SP-5 |
| H-10 | Agregasi berbobot IHK | LA-1 | dbt Gold + `ml/` | Bobot berjumlah 1; semua harga naik x% → agregat naik x% | SP-5 |
| H-11 | Robust z-score kualitas data | DE-5 | `pipeline/.../contracts/` | Outlier sintetis terdeteksi; data normal → tingkat alarm rendah | SP-1 |
| H-12 | Hash chain kanonik | DB-7 | `pipeline/`/`ml/` lalu Rust | Python & Rust menghasilkan hash identik; ubah 1 field → verifikasi gagal | SP-2, SP-4 |
| H-13 | Temperature scaling + ECE | AI-6 | `ml/.../models/hawkometer/` | T = 1 tidak mengubah prediksi; log loss validasi tidak naik | SP-6 |
| H-14 | Normalisasi adjacency GCN | LA-6 | `ml/.../models/price_graph/` | `Â` simetris; eigenvalue di [−1, 1] | SP-8 |

**H-1 · Metrik distribusi**
```
L_τ(y, q) = max( τ (y − q), (τ − 1)(y − q) )
CRPS(F, y) = 2 ∫₀¹ L_τ(y, q_τ) dτ  ≈  (2/K) Σ_k L_τk(y, q_τk)        (aproksimasi K kuantil)
Coverage_80 = (1/n) Σ 1[ q10_i ≤ y_i ≤ q90_i ]                       (target 75–85%, NFR-13)
```
CRPS hasil aproksimasi hanya sebanding antar model dengan **himpunan kuantil yang sama**
(q05…q95 di Ledger).

**H-2 · Diebold-Mariano**
```
d_t  = L(e_model,t) − L(e_baseline,t)
DM   = d̄ / sqrt( (γ̂_0 + 2 Σ_{k=1}^{h−1} γ̂_k) / n )          (γ̂_k = autokovarians d pada lag k)
DM*  = DM · sqrt( (n + 1 − 2h + h(h − 1)/n) / n )            (koreksi Harvey-Leybourne-Newbold)
```
DM* dibandingkan dengan distribusi t dengan n − 1 derajat bebas. Varians HAC diperlukan karena
error forecast horizon h saling berkorelasi hingga lag h − 1.

**H-3 · Moving block bootstrap**
Potong deret `d_t` menjadi blok tumpang tindih panjang `ℓ ≈ n^(1/3)`, ambil blok acak dengan
pengembalian sampai panjang n, hitung statistik; ulangi B kali (mis. 2.000). Bootstrap biasa
merusak autokorelasi sehingga interval terlalu sempit.

**H-4 · Conformalized quantile regression + adaptive conformal**
```
Skor kalibrasi:   s_i = max( q_lo(x_i) − y_i,  y_i − q_hi(x_i) )
Koreksi:          Q = nilai ke-⌈(n + 1)(1 − α)⌉ terkecil dari s_i      (n residual terbaru)
Interval:         [ q_lo(x) − Q,  q_hi(x) + Q ]
ACI:              α_{t+1} = α_t + γ (α − err_t),   err_t = 1 bila y_t di luar interval
```
Jaminan coverage conformal mengandaikan exchangeability, yang dilanggar deret waktu. ACI
memperbaikinya secara online: interval melebar otomatis saat rezim berubah. γ kecil (mis. 0,005);
nilainya dipilih di backtest.

**H-6 · Peluang melewati ambang c**
Dari pasangan (τ_k, q_τk) yang sudah terurut (H-7), CDF diinterpolasi linear:
`F(c) ≈ τ_k + (τ_{k+1} − τ_k)(c − q_τk)/(q_τk+1 − q_τk)`, lalu `P(X > c) = 1 − F(c)`.
Di luar [q05, q95] **tidak diekstrapolasi**: tampilkan "< 5%" atau "> 95%".

---

## 9. Checklist Teori per Sub-Proyek

Bagian "Dasar teori" di desain singkat setiap SP (T-01) minimal menyebut ID berikut.

| SP | Teori wajib | Pertanyaan yang harus dijawab di desain |
|---|---|---|
| SP-0 | DB-6 | Hak apa saja yang dimiliki `web_reader` & `pipeline_writer`? |
| SP-1 | DB-1, DB-2, DB-3, DB-5, DB-8, DE-1–DE-6, H-11 | Invariant bitemporal apa yang diuji? Apakah merge idempoten? |
| SP-2 | DB-6, DB-7, DE-7, AI-1, TS-2, TS-3, H-1–H-3, H-12 | Metrik apa yang jadi loss? Bagaimana uji signifikansi kemenangan atas baseline? |
| SP-3 | LA-5, AI-2, AI-5, AI-7, TS-1, TS-3, H-4–H-7 | Berapa rezim dan kenapa? Asumsi Markov/durasi geometrik masuk akal? Coverage 80% tercapai? |
| SP-4 | AI-2, DB-7, T-04, H-4–H-7, H-12 | Sumber selisih numerik Python vs Rust di mana (urutan penjumlahan, `logsumexp`)? |
| SP-5 | LA-1–LA-4, TS-1, TS-4, TS-5, AI-5, H-8–H-10 | Berapa parameter vs jumlah observasi? Bobot IHK dari mana? PCA di-fit per fold? |
| SP-6 | LA-7, AI-1, AI-3, AI-4, AI-6, H-13 | Skema label & strategi sampling? Probabilitas terkalibrasi (ECE)? |
| SP-7 | LA-7, AI-3, TS-6 | Apakah indeks menambah akurasi out-of-sample, bukan hanya signifikan Granger? |
| SP-8 | LA-6, TS-6, H-14 | Desain adjacency apa yang diuji dan kenapa? |
| SP-9 | LA-2, LA-8, TS-1 | Asumsi identifikasi apa (parallel trends / shock eksogen) dan bagaimana diuji? |
| SP-10 | LA-7, AI-3, AI-4 | Ukuran ketidakcocokan didefinisikan bagaimana secara matematis? |
| SP-11 | LA-2, LA-4, AI-5 | Fitur radiance apa, dan baseline tren apa yang harus dikalahkan? |

---

## 10. Referensi

- Hyndman & Athanasopoulos, *Forecasting: Principles and Practice* (3rd ed.), otexts.com/fpp3: TS-1–TS-3.
- Rabiner (1989), *A Tutorial on Hidden Markov Models and Selected Applications in Speech Recognition*: AI-2, LA-5.
- Hamilton (1989), Markov-switching untuk deret ekonomi: SP-3.
- Gneiting & Raftery (2007), *Strictly Proper Scoring Rules, Prediction, and Estimation*: AI-1, H-1.
- Diebold & Mariano (1995); Harvey, Leybourne & Newbold (1997): H-2.
- Künsch (1989), block bootstrap untuk data dependen: H-3.
- Romano, Patterson & Candès (2019), *Conformalized Quantile Regression*: H-4.
- Gibbs & Candès (2021), *Adaptive Conformal Inference Under Distribution Shift*: H-4.
- Xu & Xie (2021), EnbPI (ICML): H-4, `PLAN.md` SP-3.
- Chernozhukov, Fernández-Val & Galichon (2010), quantile rearrangement: AI-7, H-7.
- Ghysels, Santa-Clara & Valkanov (2004), MIDAS: TS-5.
- Stock & Watson (2002), dynamic factor model untuk forecasting: LA-4.
- Kipf & Welling (2017), GCN: LA-6, H-14.
- Vaswani dkk. (2017), *Attention Is All You Need*: LA-7.
- Guo dkk. (2017), *On Calibration of Modern Neural Networks*: AI-6, H-13.
- Jordà (2005), local projections: LA-8.
- Snodgrass, *Developing Time-Oriented Database Applications in SQL*: DB-1–DB-3.
- Kleppmann, *Designing Data-Intensive Applications*: DB-2, DB-7, DE-2.
