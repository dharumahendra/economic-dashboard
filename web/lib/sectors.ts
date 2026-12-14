// A sector's color follows it everywhere: the home page, its page header, and its charts.
export const sectors = {
  ekonomi: {
    name: "Ekonomi",
    href: "/economic",
    color: "#946000",
    description:
      "Inflasi, pertumbuhan ekonomi, dan nilai tukar rupiah terhadap dolar AS.",
  },
  sosial: {
    name: "Sosial",
    href: "/social",
    color: "#3C64B1",
    description: "Tingkat pengangguran terbuka menurut pendidikan terakhir.",
  },
} as const;

export const upcomingSectors = [
  {
    name: "Pendidikan",
    description:
      "Angka melek huruf, partisipasi sekolah, dan rasio guru terhadap murid.",
  },
  {
    name: "Kesehatan",
    description:
      "Harapan hidup, prevalensi stunting, dan sebaran fasilitas kesehatan.",
  },
  {
    name: "Pariwisata",
    description:
      "Kunjungan wisatawan mancanegara, tingkat hunian hotel, dan devisa pariwisata.",
  },
  {
    name: "Prasarana",
    description:
      "Panjang jalan tol, akses air bersih, dan jangkauan internet.",
  },
  {
    name: "Lingkungan",
    description: "Kualitas udara, luas tutupan hutan, dan emisi karbon.",
  },
  {
    name: "Energi",
    description:
      "Bauran energi terbarukan, konsumsi listrik, dan produksi minyak dan gas.",
  },
] as const;
