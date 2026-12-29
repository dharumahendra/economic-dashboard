import type { Metadata } from "next";
import { Plus_Jakarta_Sans } from "next/font/google";
import { SiteHeader } from "@/components/SiteHeader";
import "./globals.css";

// Plus Jakarta Sans was drawn by Tokotype for Jakarta's city identity.
const jakarta = Plus_Jakarta_Sans({
  variable: "--font-jakarta",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: { default: "Indonesia360", template: "%s | Indonesia360" },
  description:
    "Statistik publik Indonesia dalam grafik yang mudah dibaca: inflasi, pertumbuhan ekonomi, kurs rupiah, dan pengangguran.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="id" className="motion-safe:scroll-smooth">
      <body className={`${jakarta.variable} antialiased`}>
        <a
          href="#konten"
          className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-3 focus:z-50 focus:rounded-md focus:bg-ink focus:px-3 focus:py-2 focus:text-paper"
        >
          Langsung ke konten
        </a>
        <SiteHeader />
        <main id="konten">{children}</main>
        <footer className="border-t border-rule">
          <p className="mx-auto max-w-6xl px-4 py-8 text-sm text-ink-soft sm:px-6">
            Indonesia360 dibuat oleh Dharu Bintang. Data dari BPS, Bank
            Indonesia (termasuk PIHPS), World Bank, Frankfurter (Bank Sentral Eropa), dan
            ExchangeRate-API.
          </p>
        </footer>
      </body>
    </html>
  );
}
