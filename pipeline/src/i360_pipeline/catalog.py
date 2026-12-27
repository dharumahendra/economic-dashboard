"""Series catalog: what each `series_id` in Silver means (PLAN §6.3, the Silver `series` table).

Every observation must belong to a series listed here; the quality checks reject anything else.
`min_value`/`max_value` are the plausible range used by the range check (PLAN §6.4).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import polars as pl

from i360_pipeline.regions import NATIONAL, bps_cpi_regions, pihps_regions, regions

LICENSE_WORLD_BANK = "CC BY 4.0 (World Bank Open Data)"
LICENSE_BPS = "BPS: wajib mencantumkan BPS sebagai sumber"
LICENSE_ERAPI = "ExchangeRate-API terms (free plan, attribution)"
LICENSE_BI = "© Bank Indonesia; cantumkan Bank Indonesia sebagai sumber"
LICENSE_PIHPS = "PIHPS Nasional, © Bank Indonesia; cantumkan sebagai sumber"
LICENSE_ECB = "ECB reference rates via Frankfurter (free reuse, cite ECB)"


@dataclass(frozen=True)
class Series:
    series_id: str
    name: str
    unit: str
    frequency: str  # annual | monthly | workday | daily | event (holds until the next one)
    sources: tuple[str, ...]  # Silver `source` values allowed to write this series
    license: str
    description: str
    min_value: float
    max_value: float
    # Checked for freshness and spikes. False for the regional members of a large family, whose
    # national series already shows whether the source is up to date.
    headline: bool = True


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


CPI_GROUPS = {
    1: "Makanan, minuman, dan tembakau",
    2: "Pakaian dan alas kaki",
    3: "Perumahan, air, listrik, dan bahan bakar rumah tangga",
    4: "Perlengkapan, peralatan, dan pemeliharaan rutin rumah tangga",
    5: "Kesehatan",
    6: "Transportasi",
    7: "Informasi, komunikasi, dan jasa keuangan",
    8: "Rekreasi, olahraga, dan budaya",
    9: "Pendidikan",
    10: "Penyediaan makanan dan minuman/restoran",
    11: "Perawatan pribadi dan jasa lainnya",
}
# measure -> (name, unit, plausible range of the total, plausible range of one group)
_CPI_MEASURES = {
    "index": ("Indeks harga konsumen", "2022=100", (50.0, 300.0), (30.0, 500.0)),
    "mtm": ("Inflasi bulanan (m-to-m)", "%", (-15.0, 30.0), (-60.0, 150.0)),
    "yoy": ("Inflasi tahunan (y-on-y)", "%", (-25.0, 100.0), (-60.0, 150.0)),
}


def cpi_series_id(measure: str, region: str, group: int | None = None) -> str:
    middle = "" if group is None else f"group{group:02d}."
    return f"bps.cpi.{measure}.{middle}{region}"


def _cpi_series(measure: str, group: int | None) -> list[Series]:
    name, unit, total_range, group_range = _CPI_MEASURES[measure]
    low, high = total_range if group is None else group_range
    suffix = "" if group is None else f", {CPI_GROUPS[group]}"
    return [
        Series(
            cpi_series_id(measure, code, group),
            f"{name}{suffix}: {regions()[code].name}",
            unit,
            "monthly",
            ("bps",),
            LICENSE_BPS,
            "BPS WebAPI, survei harga konsumen di 150 kabupaten/kota. Deret m-to-m mulai 2017 "
            "dan melewati pergantian tahun dasar; indeks dan y-on-y mulai 2024 (2022=100).",
            low,
            high,
            headline=code == NATIONAL,
        )
        for code in sorted(code for _, code in bps_cpi_regions().values())
    ]


@dataclass(frozen=True)
class Commodity:
    slug: str
    name: str  # as Bank Indonesia calls it; a different name is a contract break
    min_price: float  # IDR/kg
    max_price: float


# The ranges are wider than every believable price since 2018. What falls outside are typing errors
# in the source, such as garlic at 420,000 or premium rice at 1,000.
PIHPS_COMMODITIES = {
    "com_1": Commodity("beras_bawah_1", "Beras Kualitas Bawah I", 4e3, 6e4),
    "com_2": Commodity("beras_bawah_2", "Beras Kualitas Bawah II", 4e3, 6e4),
    "com_3": Commodity("beras_medium_1", "Beras Kualitas Medium I", 4e3, 6e4),
    "com_4": Commodity("beras_medium_2", "Beras Kualitas Medium II", 4e3, 6e4),
    "com_5": Commodity("beras_super_1", "Beras Kualitas Super I", 4e3, 6e4),
    "com_6": Commodity("beras_super_2", "Beras Kualitas Super II", 4e3, 6e4),
    "com_7": Commodity("daging_ayam", "Daging Ayam Ras Segar", 1e4, 1.5e5),
    "com_8": Commodity("daging_sapi_1", "Daging Sapi Kualitas 1", 4e4, 3e5),
    "com_9": Commodity("daging_sapi_2", "Daging Sapi Kualitas 2", 4e4, 3e5),
    "com_10": Commodity("telur_ayam", "Telur Ayam Ras Segar", 8e3, 1e5),
    "com_11": Commodity("bawang_merah", "Bawang Merah Ukuran Sedang", 5e3, 2e5),
    "com_12": Commodity("bawang_putih", "Bawang Putih Ukuran Sedang", 5e3, 2e5),
    "com_13": Commodity("cabai_merah_besar", "Cabai Merah Besar", 2.5e3, 3.5e5),
    "com_14": Commodity("cabai_merah_keriting", "Cabai Merah Keriting", 2.5e3, 3.5e5),
    "com_15": Commodity("cabai_rawit_hijau", "Cabai Rawit Hijau", 2.5e3, 3.5e5),
    "com_16": Commodity("cabai_rawit_merah", "Cabai Rawit Merah", 2.5e3, 3.5e5),
    "com_17": Commodity("minyak_curah", "Minyak Goreng Curah", 4e3, 8e4),
    "com_18": Commodity("minyak_kemasan_1", "Minyak Goreng Kemasan Bermerk 1", 4e3, 1e5),
    "com_19": Commodity("minyak_kemasan_2", "Minyak Goreng Kemasan Bermerk 2", 4e3, 1e5),
    "com_20": Commodity("gula_premium", "Gula Pasir Kualitas Premium", 5e3, 6e4),
    "com_21": Commodity("gula_lokal", "Gula Pasir Lokal", 5e3, 6e4),
}


def pihps_series_id(commodity: str, region: str) -> str:
    return f"pihps.trad.{PIHPS_COMMODITIES[commodity].slug}.{region}"


def _pihps_series(commodity: str) -> list[Series]:
    spec = PIHPS_COMMODITIES[commodity]
    return [
        Series(
            pihps_series_id(commodity, code),
            f"{spec.name}: {regions()[code].name}",
            "IDR/kg",
            "workday",
            ("pihps",),
            LICENSE_PIHPS,
            "Harga harian di pasar tradisional, hari kerja sejak 2018.",
            spec.min_price,
            spec.max_price,
            headline=code == NATIONAL,
        )
        for code in sorted(pihps_regions().values())
    ]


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
    *(s for measure in _CPI_MEASURES for s in _cpi_series(measure, None)),
    *(s for measure in ("index", "yoy") for g in CPI_GROUPS for s in _cpi_series(measure, g)),
    *(s for commodity in PIHPS_COMMODITIES for s in _pihps_series(commodity)),
)

BY_ID = {s.series_id: s for s in SERIES}


def series_table() -> pl.DataFrame:
    """The catalog as the Silver `series` table."""
    rows = [{**asdict(s), "sources": ",".join(s.sources)} for s in SERIES]
    return pl.DataFrame(rows).sort("series_id")
