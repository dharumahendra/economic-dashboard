# pipeline/ — Data engineering (Python)

Mengambil data dari sumber (BPS, World Bank, BI, kurs, berita), menyimpannya secara bitemporal di
lake (Parquet di dataset Hugging Face privat), mengubahnya Bronze → Silver → Gold, lalu mengekspor
tabel serving ke Neon untuk dibaca `web/`.

- **Teknologi:** Python 3.12 + uv, Polars, DuckDB, dbt-duckdb, Dagster OSS, pandera.
- **Mulai diisi:** SP-1 (Fondasi data).
- **Rincian:** [`docs/PLAN.md`](../docs/PLAN.md) §5.3 (struktur folder) dan §6 (arsitektur data).

Data mentah dan hasil olahan tidak pernah di-commit ke git (lihat `.gitignore` di root).
