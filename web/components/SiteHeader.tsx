"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils";

const LINKS = [
  { href: "/economic", label: "Ekonomi" },
  { href: "/social", label: "Sosial" },
  { href: "/pipeline", label: "Status data" },
  { href: "/#tentang", label: "Tentang data" },
];

export function SiteHeader() {
  const pathname = usePathname();

  return (
    <header className="sticky top-0 z-40 border-b border-rule bg-paper">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-x-6 gap-y-2 px-4 py-3 sm:px-6">
        <Link
          href="/"
          className="text-lg font-extrabold tracking-tight text-ink"
        >
          Indonesia360
        </Link>
        <nav aria-label="Utama">
          <ul className="flex flex-wrap gap-x-5 gap-y-1 text-sm font-medium">
            {LINKS.map(({ href, label }) => {
              const current = pathname === href;
              return (
                <li key={href}>
                  <Link
                    href={href}
                    aria-current={current ? "page" : undefined}
                    className={cn(
                      "py-1 transition-colors",
                      current
                        ? "text-ink underline decoration-2 underline-offset-8"
                        : "text-ink-soft hover:text-ink",
                    )}
                  >
                    {label}
                  </Link>
                </li>
              );
            })}
          </ul>
        </nav>
      </div>
    </header>
  );
}
