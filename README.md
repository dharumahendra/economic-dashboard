# Indonesia360

[![web-ci](https://github.com/dharumahendra/economic-dashboard/actions/workflows/web-ci.yml/badge.svg)](https://github.com/dharumahendra/economic-dashboard/actions/workflows/web-ci.yml)

A public dashboard that turns official Indonesian statistics (inflation, GDP, the rupiah exchange
rate, unemployment by education level) into charts anyone can read. The UI is in Indonesian.

It is also a machine learning and data engineering portfolio project. The goal is to collect the
data through my own pipeline, **train my own models** on it (no calls to hosted AI APIs), evaluate
them honestly against simple baselines, and publish every forecast so it can be scored later.

> **Status:** early stage. The web dashboard works; the data pipeline and the models are planned
> (see [Roadmap](#roadmap)). Everything runs on free tiers, with a budget of $0.

## What it shows today

| Page | Content |
|---|---|
| `/` | One-paragraph summary with the latest USD/IDR rate, inflation, GDP growth and the highest unemployment rate by education level; links to each chart |
| `/economic` | Monthly inflation (BPS), annual inflation, nominal GDP with real growth, and USD/IDR history with range filters, data tables, source attribution and related news from the last 7 days |
| `/social` | Open unemployment by education level, with a highlighted level, range filter, data table and news |
| `/pipeline` | Pipeline status: freshness per source, checks of the last run, run history, and how published figures were revised |

## Roadmap

The full plan (in Indonesian) is in [`docs/PLAN.md`](docs/PLAN.md). Work is split into sub-projects:

| # | Sub-project | What it adds |
|---|---|---|
| SP-0 | Clean-up | Monorepo layout, pnpm, ESLint, least-privilege DB roles, CI (in progress) |
| SP-1 | Data foundation | Python pipeline with a bitemporal Bronze/Silver/Gold lake (Polars, DuckDB, dbt, Dagster), daily runs on GitHub Actions |
| SP-2 | Ledger + MLOps | Rolling-origin backtests, baselines, MLflow, and an append-only, hash-chained Prediction Ledger |
| SP-3 | Rupiah Stress Radar | Exchange-rate regimes (HMM) and calibrated 1–30 day forecast bands (quantile LightGBM + conformal) |
| SP-4 | Rust serving | Daily inference moved to Rust (ONNX Runtime), with parity tests against Python |
| SP-5 | Inflation nowcast | This month's inflation per city from daily food prices |
| SP-6 | Hawk-o-meter | Fine-tuned IndoBERT scoring the tone of Bank Indonesia press releases |
| SP-7 | News sentiment index | Daily economic sentiment from news, tested for whether it improves forecasts |
| SP-8 | Price propagation map | Spatio-temporal graph network for food prices across cities |
| SP-9 | Policy simulator | Small causal models compiled to WebAssembly, running in the browser |
| SP-10 | Vocational school paradox | Skill extraction from job ads versus vocational majors |
| SP-11 | Night lights (stretch) | Regional GDP nowcast from satellite night-light data |

Every model must beat a simple baseline in backtests before it is shown; otherwise the baseline is
shown, labelled as such.

## Repository layout

```
economic-dashboard/
├── web/         # Next.js dashboard (TypeScript)
├── pipeline/    # data pipeline (Python, from SP-1)
├── ml/          # model training and evaluation (Python, from SP-2)
├── inference/   # inference service and WebAssembly simulator (Rust, from SP-4)
├── docs/        # plan, ideas, theory notes (Indonesian)
└── .github/     # CI workflows
```

Data files and model weights are not stored in git; they will live on the Hugging Face Hub.

## Tech stack

| Layer | Technology |
|---|---|
| Web | Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS 4, Recharts |
| Serving database | PostgreSQL on Neon (free tier), Prisma 5 |
| Data pipeline *(planned)* | Python 3.12, uv, Polars, DuckDB, Parquet, dbt, Dagster, pandera |
| ML training *(planned)* | scikit-learn, LightGBM, statsmodels, PyTorch, Transformers, MLflow |
| ML serving *(planned)* | Rust: `ort` (ONNX Runtime), `tract` + `wasm-bindgen` |
| Automation | GitHub Actions |

## Running the web app locally

Requirements: Node.js 24, pnpm 9 (via Corepack), a PostgreSQL database (a free Neon project is
enough), a [BPS WebAPI](https://webapi.bps.go.id/) key and an
[ExchangeRate-API](https://www.exchangerate-api.com/) key (both free).

```bash
cd web
corepack enable
pnpm install          # also generates the Prisma client
cp .env.example .env  # then fill in the values
pnpm db:push          # create the tables (uses DIRECT_URL)
pnpm db:seed          # backfill USD/IDR history from Frankfurter
pnpm update:bps       # fetch the latest data from every source
pnpm dev              # http://localhost:3000
```

| Script | What it does |
|---|---|
| `pnpm dev` / `build` / `start` | Next.js development server, production build, production server |
| `pnpm lint` / `typecheck` | ESLint and `tsc --noEmit` (both run in CI) |
| `pnpm db:push` / `db:migrate` | Apply the Prisma schema to the database |
| `pnpm db:seed` | Backfill daily USD/IDR rates from 2005 onwards |
| `pnpm update:bps` | Update inflation and GDP (World Bank), the exchange rate (ExchangeRate-API) and unemployment (BPS) |

`next build` prerenders the pages from the database, so it needs a working
`DATABASE_URL`.

### Database roles

The app follows least privilege. `DATABASE_URL` on Vercel and in CI uses a read-only role that can
only `SELECT`. Ingestion scripts use a writer role that can change rows but not the schema. Only
the Prisma CLI uses the owner role, through `DIRECT_URL`.

## Data sources

| Data | Source |
|---|---|
| Annual inflation, GDP | [World Bank Open Data](https://data.worldbank.org/) |
| Latest USD/IDR rate | [ExchangeRate-API](https://www.exchangerate-api.com/) |
| BI-Rate, JISDOR, policy press releases | [Bank Indonesia](https://www.bi.go.id/) (press release texts are stored privately, not republished) |
| USD/IDR history | [Frankfurter](https://frankfurter.dev/) (European Central Bank reference rates) |
| Monthly CPI and inflation, 150 cities | [BPS – Statistics Indonesia](https://www.bps.go.id/) |
| Daily food prices | [PIHPS Nasional, Bank Indonesia](https://www.bi.go.id/hargapangan) (daily data stored privately; only aggregates are shown) |
| Unemployment by education | [BPS – Statistics Indonesia](https://www.bps.go.id/) |
| News | Google News RSS |

The data belongs to its publishers and is subject to their terms of use.

## Documentation

All design documents are in Indonesian:

- [`docs/PLAN.md`](docs/PLAN.md): product spec, architecture, ML protocol, roadmap and decisions
- [`docs/IDEAS-ML-DE.md`](docs/IDEAS-ML-DE.md): background research for the ML and data ideas
- [`docs/TEORI.md`](docs/TEORI.md): the theory behind each sub-project (linear algebra, databases,
  data engineering, AI, time-series statistics) and the formulas implemented by hand

## License

The code is released under the [MIT License](LICENSE). This does not cover the data from the
sources above.
