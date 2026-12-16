"""Series catalog: what each `series_id` in Silver means (PLAN §6.3, the Silver `series` table).

Every observation must belong to a series listed here; the quality checks reject anything else.
`min_value`/`max_value` are the plausible range used by the range check (PLAN §6.4).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import polars as pl

LICENSE_WORLD_BANK = "CC BY 4.0 (World Bank Open Data)"
LICENSE_BPS = "BPS: wajib mencantumkan BPS sebagai sumber"
LICENSE_ERAPI = "ExchangeRate-API terms (free plan, attribution)"
LICENSE_BI = "© Bank Indonesia; cantumkan Bank Indonesia sebagai sumber"
LICENSE_ECB = "ECB reference rates via Frankfurter (free reuse, cite ECB)"


@dataclass(frozen=True)
class Series:
    series_id: str
    name: str
    unit: str
    frequency: str  # annual | daily | event (holds until the next one)
    sources: tuple[str, ...]  # Silver `source` values allowed to write this series
    license: str
    description: str
    min_value: float
    max_value: float


# BPS var 1179 rows ("vervar" codes) and the labels BPS uses for them. The labels are also the
# `category` values in the Neon `UnemploymentData` table, so a label change at BPS is a contract
# break, not a silent rename.
BPS_EDUCATION = {
    1: "Tidak/Belum Pernah Sekolah/Belum Tamat & Tamat SD",
    2: "SMP",
    3: "SMA umum",
    4: "SMA Kejuruan",
    5: "Diploma I/II/III",
    6: "Universitas",
}


def unemployment_series_id(code: int) -> str:
    return f"bps.unemployment.education.{code}"


SERIES: tuple[Series, ...] = (
    Series(
        "wb.cpi.inflation",
        "Inflasi harga konsumen (rata-rata tahunan)",
        "%",
        "annual",
        ("worldbank", "manual"),
        LICENSE_WORLD_BANK,
        "World Bank FP.CPI.TOTL.ZG: perubahan rata-rata IHK setahun terhadap tahun sebelumnya.",
        -10.0,
        1_500.0,  # not PLAN's 100: the series holds the 1966 hyperinflation (1136%)
    ),
    Series(
        "bps.cpi.inflation.dec_yoy",
        "Inflasi tahunan Desember ke Desember",
        "%",
        "annual",
        ("manual",),
        LICENSE_BPS,
        "Definisi BPS/BI: IHK Desember terhadap Desember tahun sebelumnya. Berbeda dari "
        "wb.cpi.inflation (rata-rata tahunan).",
        -10.0,
        100.0,
    ),
    Series(
        "wb.gdp.current_usd",
        "PDB nominal",
        "USD",
        "annual",
        ("worldbank", "manual"),
        LICENSE_WORLD_BANK,
        "World Bank NY.GDP.MKTP.CD: PDB harga berlaku dalam dolar AS.",
        1e9,
        1e14,
    ),
    Series(
        "wb.gdp.real_growth",
        "Pertumbuhan PDB riil",
        "%",
        "annual",
        ("worldbank", "manual"),
        LICENSE_WORLD_BANK,
        "World Bank NY.GDP.MKTP.KD.ZG: pertumbuhan PDB harga konstan.",
        -20.0,
        20.0,
    ),
    Series(
        "fx.usd_idr",
        "Kurs USD/IDR",
        "IDR per USD",
        "daily",
        ("exchangerate_api", "frankfurter"),
        f"{LICENSE_ERAPI}; {LICENSE_ECB}",
        "Satu seri: ExchangeRate-API untuk nilai harian, Frankfurter (ECB) hanya mengisi tanggal "
        "yang tidak ada dari ExchangeRate-API (keputusan 14 Des 2026).",
        1_000.0,
        100_000.0,
    ),
    Series(
        "fx.jisdor",
        "Kurs referensi JISDOR",
        "IDR per USD",
        "daily",
        ("bi",),
        LICENSE_BI,
        "Jakarta Interbank Spot Dollar Rate dari Bank Indonesia, hari kerja sejak 20 Mei 2013. "
        "Dipisah dari fx.usd_idr karena definisinya berbeda (keputusan 16 Des 2026).",
        1_000.0,
        100_000.0,
    ),
    Series(
        "bi.policy_rate",
        "BI-Rate",
        "%",
        "event",
        ("bi",),
        LICENSE_BI,
        "Suku bunga kebijakan per keputusan RDG, berlaku sampai keputusan berikutnya. Sebelum "
        "Desember 2023 bernama BI 7-Day Reverse Repo Rate. April-Juli 2016: suku bunga "
        "kebijakan resminya masih BI Rate tenor 12 bulan, yang tidak ada di seri ini.",
        0.0,
        25.0,
    ),
    *(
        Series(
            unemployment_series_id(code),
            f"Tingkat pengangguran terbuka: {label}",
            "%",
            "annual",
            ("bps",),
            LICENSE_BPS,
            "BPS WebAPI var 1179 (Sakernas), menurut pendidikan tertinggi yang ditamatkan.",
            0.0,
            100.0,
        )
        for code, label in BPS_EDUCATION.items()
    ),
)

BY_ID = {s.series_id: s for s in SERIES}


def series_table() -> pl.DataFrame:
    """The catalog as the Silver `series` table."""
    rows = [{**asdict(s), "sources": ",".join(s.sources)} for s in SERIES]
    return pl.DataFrame(rows).sort("series_id")
