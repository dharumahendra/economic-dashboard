# pipeline/ — Data engineering (Python)

Mengambil data dari sumber (BPS, World Bank, BI, kurs, berita), menyimpannya secara bitemporal di
lake (Parquet di dataset Hugging Face privat), mengubahnya Bronze → Silver → Gold, lalu mengekspor
tabel serving ke Neon untuk dibaca `web/`.

- **Teknologi:** Python 3.12 + uv, Polars, DuckDB, dbt-duckdb, Dagster OSS, pandera.
- **Mulai diisi:** SP-1 (Fondasi data).
- **Rincian:** [`docs/PLAN.md`](../docs/PLAN.md) §5.3 (struktur folder) dan §6 (arsitektur data).

Data mentah dan hasil olahan tidak pernah di-commit ke git (lihat `.gitignore` di root).

## Menjalankan

```powershell
# Sekali saja, pada lake yang masih kosong: arsip WDI, histori kurs dari Neon, semua tahun BPS
uv run --env-file pipeline/.env python -m i360_pipeline run --lake C:\tmp\lake --backfill --export dry-run

# Run harian (yang dijalankan daily.yml): tarik lake dari HF, ingest, merge, push, ekspor ke Neon
uv run --env-file pipeline/.env python -m i360_pipeline run --lake C:\tmp\lake2
```

- `--local`: tanpa tarik/dorong ke HF, bekerja pada folder lake apa adanya.
- `--export dry-run`: hanya membaca Neon dan melaporkan baris yang akan ditambah/diubah.
- Setiap run memakai folder kosong baru; run harian menolak lake yang belum di-backfill.

Alur aset Dagster (`assets.py`): `lake → backfill → worldbank, fx, bps, bps_cpi, bi_rate, jisdor,
food_prices, manual, news → silver → press_releases → lake_commit`, dan `silver → gold`; terakhir
`neon_export`. Langkah-langkahnya fungsi biasa di `steps.py` sehingga bisa diuji tanpa Dagster.

## Gold (dbt)

Proyek dbt di `dbt/` mengubah Silver menjadi tabel siap pakai di `<lake>/gold/*.parquet`, lalu
mengujinya. Dijalankan otomatis oleh aset `gold` (`gold.py`), yang mengirim lokasi file lake.

## Tes

`uv run pytest`. Tes ekspor butuh database Postgres lokal yang kosong di `TEST_DATABASE_URL` (isinya
dihapus oleh tes); tanpa itu tes tersebut dilewati. CI selalu menjalankannya.
