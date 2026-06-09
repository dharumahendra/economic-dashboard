"use client";

import { useState, useEffect } from "react";
import { Navbar } from "../components/Navigation";
import FloatingLines from "../components/FloatingLines";
import Link from "next/link";

const DASHBOARD_DATA = [
  {
    id: "ekonomi",
    title: "EKONOMI",
    subtitle: "Makro & Keuangan",
    desc: "Pantau denyut nadi ekonomi nasional melalui indikator utama seperti Inflasi, PDB, dan Kurs Rupiah.",
    color: "from-amber-800 to-amber-400",
    bgImage:
      "https://images.unsplash.com/photo-1618044733300-9472054094ee?q=80&w=1171&auto=format&fit=crop&ixlib=rb-4.1.0&ixid=M3wxMjA3fDB8MHxwaG90by1wYWdlfHx8fGVufDB8fHx8fA%3D%3D",
    link: "/economic",
    features: [
      {
        label: "Grafik Inflasi (YoY)",
        icon: "📈",
      },
      {
        label: "Analisis Pertumbuhan PDB",
        icon: "📊",
      },
      {
        label: "Pergerakan Kurs JISDOR",
        icon: "💱",
      },
      {
        label: "Dan yang lainnya",
        icon: "💱",
      },
    ],
  },
  {
    id: "sosial",
    title: "SOSIAL",
    subtitle: "Kependudukan",
    desc: "Visualisasi data kesejahteraan, kemiskinan, dan penyerapan tenaga kerja di seluruh Indonesia.",
    color: "from-purple-600 to-pink-400",
    bgImage:
      "https://images.unsplash.com/photo-1454923634634-bd1614719a7b?q=80&w=1170&auto=format&fit=crop&ixlib=rb-4.1.0&ixid=M3wxMjA3fDB8MHxwaG90by1wYWdlfHx8fGVufDB8fHx8fA%3D%3D",
    link: "/social",
    features: [
      {
        label: "Tingkat Pengangguran",
        icon: "👥",
      },
      {
        label: "Tingkat Kemiskinan",
        icon: "🗺️",
      },
      {
        label: "Rasio Ketimpangan (Gini)",
        icon: "⚖️",
      },
      {
        label: "Dan yang lainnya",
        icon: "⚖️",
      },
    ],
  },
  {
    id: "pendidikan",
    title: "EDUKASI",
    subtitle: "Pendidikan & SDM",
    desc: "Melihat lebih dekat kualitas pendidikan, angka putus sekolah, dan rasio guru-murid.",
    color: "from-blue-600 to-cyan-400 to-teal-400",
    bgImage:
      "https://images.unsplash.com/photo-1524995997946-a1c2e315a42f?q=80&w=1170&auto=format&fit=crop&ixlib=rb-4.1.0&ixid=M3wxMjA3fDB8MHxwaG90by1wYWdlfHx8fGVufDB8fHx8fA%3D%3D",
    link: "/education",
    features: [
      {
        label: "Statistik Melek Huruf",
        icon: "📖",
      },
      {
        label: "Beban Mengajar Guru",
        icon: "🧑‍🏫",
      },
      {
        label: "Partisipasi Usia Sekolah",
        icon: "🎒",
      },
      {
        label: "Dan yang lainnya",
        icon: "🎒",
      },
    ],
  },
  {
    id: "kesehatan",
    title: "KESEHATAN",
    subtitle: "Kesehatan Nasional",
    desc: "Statistik harapan hidup, gizi buruk (stunting), dan sebaran fasilitas kesehatan.",
    color: "from-emerald-600 to-teal-400",
    bgImage:
      "https://images.unsplash.com/photo-1641757625075-d018760a4fb5?q=80&w=880&auto=format&fit=crop&ixlib=rb-4.1.0&ixid=M3wxMjA3fDB8MHxwaG90by1wYWdlfHx8fGVufDB8fHx8fA%3D%3D",
    link: "health",
    features: [
      {
        label: "Statistik Melek Huruf",
        icon: "📖",
      },
      {
        label: "Beban Mengajar Guru",
        icon: "🧑‍🏫",
      },
      {
        label: "Partisipasi Usia Sekolah",
        icon: "🎒",
      },
      {
        label: "Dan yang lainnya",
        icon: "🎒",
      },
    ],
  },
  {
    id: "pariwisata",
    title: "PARIWISATA",
    subtitle: "Daya Tarik Wisata",
    desc: "Pantau pemerataan pembangunan jalan tol, bendungan, dan akses air bersih.",
    color: "from-amber-600 to-yellow-400",
    bgImage:
      "https://plus.unsplash.com/premium_photo-1661955632358-85564b2810b2?q=80&w=1170&auto=format&fit=crop&ixlib=rb-4.1.0&ixid=M3wxMjA3fDB8MHxwaG90by1wYWdlfHx8fGVufDB8fHx8fA%3D%3D",
    link: "/infrastructure",
    features: [
      {
        label: "Panjang Jalan Tol",
        icon: "🛣️",
      },
      {
        label: "Akses Air Bersih",
        icon: "🚰",
      },
      {
        label: "Koneksi Internet",
        icon: "📡",
      },
      {
        label: "Dan yang lainnya",
        icon: "🎒",
      },
    ],
  },
  {
    id: "infrastruktur",
    title: "PRASARANA",
    subtitle: "Infrastruktur",
    desc: "Pantau pemerataan pembangunan jalan tol, bendungan, dan akses air bersih.",
    color: "from-amber-600 to-yellow-400",
    bgImage:
      "https://images.unsplash.com/photo-1536099629323-44806c1ea264?q=80&w=765&auto=format&fit=crop&ixlib=rb-4.1.0&ixid=M3wxMjA3fDB8MHxwaG90by1wYWdlfHx8fGVufDB8fHx8fA%3D%3D",
    link: "/infrastructure",
    features: [
      {
        label: "Panjang Jalan Tol",
        icon: "🛣️",
      },
      {
        label: "Akses Air Bersih",
        icon: "🚰",
      },
      {
        label: "Koneksi Internet",
        icon: "📡",
      },
      {
        label: "Dan yang lainnya",
        icon: "🎒",
      },
    ],
  },
  {
    id: "lingkungan",
    title: "ALAM",
    subtitle: "Lingkungan Hidup",
    desc: "Data deforestasi, indeks kualitas udara (AQI), dan pengelolaan limbah.",
    color: "from-lime-600 to-green-400",
    bgImage:
      "https://images.unsplash.com/photo-1464822759023-fed622ff2c3b?q=80&w=1170&auto=format&fit=crop",
    link: "/environment",
    features: [
      {
        label: "Kualitas Udara",
        icon: "💨",
      },
      { label: "Luas Hutan", icon: "🌲" },
      {
        label: "Emisi Karbon",
        icon: "🏭",
      },
      {
        label: "Dan yang lainnya",
        icon: "🎒",
      },
    ],
  },
  {
    id: "energi",
    title: "ENERGI",
    subtitle: "Sumber Daya",
    desc: "Transisi energi terbarukan, konsumsi listrik, dan produksi minyak & gas.",
    color: "from-orange-600 to-amber-400",
    bgImage:
      "https://images.unsplash.com/photo-1473341304170-971dccb5ac1e?q=80&w=1170&auto=format&fit=crop",
    link: "/energy",
    features: [
      { label: "Bauran EBT", icon: "☀️" },
      {
        label: "Konsumsi Listrik",
        icon: "⚡",
      },
      { label: "Produksi Migas", icon: "🛢️" },
      {
        label: "Dan yang lainnya",
        icon: "🎒",
      },
    ],
  },
];

export default function HomePage() {
  const [scrollY, setScrollY] = useState(0);

  useEffect(() => {
    const handleScroll = () => setScrollY(window.scrollY);
    window.addEventListener("scroll", handleScroll);
    handleScroll();
    return () => window.removeEventListener("scroll", handleScroll);
  }, []);

  return (
    <div className="bg-black h-max selection:bg-white/30">
      {/* ================= HERO SECTION ================= */}
      <section className="relative min-h-screen flex flex-col items-center justify-center overflow-hidden">
        <div className="absolute inset-0 z-0 pointer-events-none ">
          <FloatingLines
            enabledWaves={["middle", "top", "bottom"]}
            lineCount={5}
            lineDistance={5}
            bendRadius={5}
            bendStrength={0.5}
            interactive={true}
            parallax={true}
          />
          <div className="absolute inset-0 bg-linear-to-t from-black via-black/10 to-transparent"></div>
        </div>

        <div className="fixed top-4 z-50 w-full flex justify-center">
          <Navbar />
        </div>

        <div className="relative z-10 text-center max-w-max px-4 pointer-events-none">
          <h3
            className={`text-white text-5xl md:text-8xl lato-black tracking-tight transition-all duration-700 transform ${scrollY > 180 ? "opacity-30 scale-90 blur-sm" : "opacity-100 scale-100 blur-0"}`}
          >
            <span className="text-transparent bg-clip-text bg-linear-to-l from-white to-gray-500">
              IND
            </span>
            <span>ONESIA</span>
            <span className="text-transparent bg-clip-text bg-linear-to-r from-white to-gray-500">
              360
            </span>
          </h3>
          <p
            className={`text-gray-400 mt-6 text-lg tracking-widest uppercase transition-opacity duration-500 ${scrollY > 240 ? "opacity-30" : "opacity-100"}`}
          >
            Data Intelligence Platform
          </p>
        </div>

        <div
          className={`absolute bottom-10 animate-bounce transition-opacity duration-300 ${scrollY > 50 ? "opacity-0" : "opacity-100"}`}
        >
          <svg
            className="w-6 h-6 text-white/50"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M19 14l-7 7m0 0l-7-7m7 7V3"
            />
          </svg>
        </div>
      </section>

      {/* ================= SHOWCASE: EXPANDABLE HORIZON CARDS ================= */}
      <AboutSection />
      <HorizontalCard />
    </div>
  );
}

function AboutSection() {
  return (
    <section
      id="about"
      className="relative z-20 bg-black py-32 md:py-15 px-6 border-t border-white/5 flex flex-col 
      items-center justify-center scroll-mt-15"
    >
      <div className="max-w-4xl mx-auto text-center">
        {/* Label Atas dengan Garis */}
        <div className="flex items-center justify-center gap-4 mb-8">
          <div className="h-px w-8 md:w-16 bg-white/20"></div>
          <span className="font-mono text-sm text-gray-400 tracking-[0.3em] uppercase">
            About Platform
          </span>
          <div className="h-px w-8 md:w-16 bg-white/20"></div>
        </div>

        {/* Statement Utama */}
        <h2 className="text-3xl lato-regular md:text-5xl lg:text-6xl lato-regular text-white leading-[1.2] mb-8">
          Reading <br className="hidden md:block" />
          <span className="lato-regular text-transparent bg-clip-text bg-linear-to-r from-white to-gray-600">
            reality of Indonesia
          </span>
          , based on objective statistics.
        </h2>

        {/* Sub-teks (Pendek aja) */}
        <p className="text-gray-400 lato-light text-lg md:text-xl max-w-2xl mx-auto leading-relaxed mb-20">
          Data publik nasional seringkali tersebar dalam format dokumen yang
          kaku. Platform ini menarik indikator utama dari 7 sektor krusial—mulai
          dari ekonomi hingga energi—dan merangkumnya ke dalam satu dasbor
          visual. Tanpa opini tambahan, murni menyajikan angka dari data.
        </p>
      </div>
    </section>
  );
}

function HorizontalCard() {
  return (
    <section id="exploration" className="bg-black min-h-screen scroll-mt-30">
      <div>
        <div className="flex items-center justify-center gap-4 mb-2">
          <div className="h-px w-8 md:w-16 bg-white/20"></div>
          <span className="font-mono text-sm text-gray-400 tracking-[0.3em] uppercase">
            What do you want to know?
          </span>
          <div className="h-px w-8 md:w-16 bg-white/20"></div>
        </div>

        <div className="pt-10 pb-20 border-t border-white/5 flex relative z-20 items-center justify-center">
          <div className="w-full max-w-7xl px-10 min-h-200 flex flex-col gap-9">
            <div className="flex-1 flex-col flex md:flex-row gap-4">
              {DASHBOARD_DATA.slice(0, 4).map((card, index) => (
                <DashboardCard key={index} card={card} />
              ))}
            </div>
            <div className="flex-1 flex-col flex md:flex-row gap-4">
              {DASHBOARD_DATA.slice(4, 8).map((card, index) => (
                <DashboardCard key={index} card={card} />
              ))}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

function DashboardCard({ card }: { card: any }) {
  return (
    <Link
      href={card.link}
      className={`group relative flex-1 hover:flex-[2.5] transition-all duration-500 ease-[cubic-bezier(0.25,1,0.5,1)]
        overflow-hidden rounded-3xl border border-white/10 bg-zinc-900 cursor-pointer min-h-150`}
    >
      {/* BACKGROUND IMAGE */}
      <div
        className="absolute inset-0 bg-cover bg-center opacity-20 grayscale group-hover:grayscale-0 group-hover:opacity-40 transition-all duration-700"
        style={{ backgroundImage: `url('${card.bgImage}')` }}
      ></div>
      <div className="absolute inset-0 bg-linear-to-t from-black via-black/30 to-transparent"></div>

      {/* KONTEN COLLAPSED */}
      <div className="absolute inset-0 flex flex-col items-center justify-center group-hover:opacity-0 transition-opacity duration-300 delay-100">
        <h2 className="text-2xl md:text-[2.5rem] lato-bold text-white/30 tracking-widest uppercase text-center whitespace-nowrap leading-tight">
          {card.title}
        </h2>
      </div>

      {/* KONTEN EXPANDED */}
      <div
        className="absolute inset-0 p-8 md:p-12 flex flex-col justify-end opacity-0 group-hover:opacity-100 
      duration-150 delay-0 translate-y-4 transition-all group-hover:duration-500 group-hover:delay-200"
      >
        <div className="mb-auto">
          <span
            className={`inline-block px-3 py-1 rounded-full text-xs lato-bold bg-linear-to-r ${card.color} text-white mb-4`}
          >
            {card.subtitle}
          </span>
          <h2 className="text-4xl md:text-5xl lato-black text-white mb-3 leading-tight">
            {card.title}
          </h2>
          <p className="text-gray-300 lato-light max-w-md text-sm leading-relaxed">
            {card.desc}
          </p>
        </div>

        <div className="mt-4 border-t border-white/10 pt-4">
          <div className="flex flex-col gap-2">
            {card.features.map((feature: any, idx: number) => (
              <div
                key={idx}
                className="flex items-center gap-3 bg-white/5 rounded-lg p-2 md:p-3 
                hover:bg-white/10 hover:translate-x-1 transition-all 
                border border-white/5 hover:border-white/20"
              >
                <span className="text-lg bg-white/10 p-1.5 rounded-md">
                  {feature.icon}
                </span>
                <span className="text-xs md:text-sm text-gray-200 lato-regular">
                  {feature.label}
                </span>
              </div>
            ))}
          </div>
        </div>

        <div className="mt-6">
          <button className="flex items-center gap-2 cursor-pointer text-white text-sm lato-bold hover:gap-4 transition-all">
            Open Dashboard
            <svg
              className="w-4 h-4"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M17 8l4 4m0 0l-4 4m4-4H3"
              />
            </svg>
          </button>
        </div>
      </div>
      <div
        className={`absolute bottom-0 left-0 w-full h-1.5 bg-linear-to-r ${card.color}`}
      ></div>
    </Link>
  );
}
