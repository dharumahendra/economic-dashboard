import Link from "next/link";

export function Navbar() {
  return (
    <nav className="sticky top-4 bg-black/40 backdrop-blur-md z-50 w-[90%] md:max-w-max mx-auto border border-white/20 rounded-full shadow-2xl flex items-center justify-between px-6 py-3">
      {/* 1. BAGIAN KIRI: Logo */}
      <Link href="/" className="flex flex-col group">
        <h3 className="lato-black text-white tracking-widest text-sm md:text-base">
          INDONESIA
          <span className="lato-black text-gray-500 transition-colors group-hover:text-white">
            360
          </span>
        </h3>
        <p className="lato-regular text-[9px] uppercase tracking-widest text-gray-500 group-hover:text-gray-400 transition-colors">
          by Dharu Bintang
        </p>
      </Link>

      {/* 2. BAGIAN TENGAH: Menu Utama (Lebih sedikit & elegan) */}
      <div className="lato-bold hidden md:flex items-center gap-10 ml-12 mr-8 text-sm font-medium text-gray-400">
        <Link href="/" className="hover:text-white transition-colors">
          Home
        </Link>
        <Link href="#about" className="hover:text-white transition-colors">
          About
        </Link>
        <Link href="#exploration" className="hover:text-white transition-colors">
          Eksplorasi
        </Link>
      </div>

      <div className="flex items-center gap-4">
        {/* SEARCH */}
        <button className="text-gray-400 cursor-pointer hover:text-white transition-colors p-2 rounded-full hover:bg-white/10">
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
              d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
            />
          </svg>
        </button>

        <button className="hidden md:block cursor-pointer bg-white text-black px-5 py-2 rounded-full text-xs font-bold uppercase tracking-wider hover:scale-105 hover:bg-gray-200 transition-all duration-300">
          Start
        </button>

        {/* HAMBURGER */}
        <button className="md:hidden text-gray-400 hover:text-white">
          <svg
            className="w-6 h-6"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M4 6h16M4 12h16M4 18h16"
            />
          </svg>
        </button>
      </div>
    </nav>
  );
}
