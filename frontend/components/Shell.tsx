"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { Logo, Button, cn } from "./ui";
import { Icon } from "./Icons";
import type { AuthUser } from "@/lib/api";

const NAV = [
  { href: "/", label: "Workspace" },
  { href: "/method", label: "Method" },
];

export function Shell({
  children,
  user,
  onSignOut,
}: { children: ReactNode; user?: AuthUser | null; onSignOut?: () => void }) {
  const pathname = usePathname();
  const [scrolled, setScrolled] = useState(false);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 10);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    setOpen(false);
  }, [pathname]);

  const isActive = (href: string) => (href === "/" ? pathname === "/" : pathname.startsWith(href));

  return (
    <div className="min-h-screen">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-[80] focus:rounded-full focus:bg-ink focus:px-5 focus:py-3 focus:text-sm focus:font-bold focus:text-white"
      >
        Skip to content
      </a>

      <header className="fixed inset-x-0 top-0 z-50 px-4 pt-4 sm:px-6">
        <div
          className={cn(
            "mx-auto flex max-w-7xl items-center justify-between gap-4 rounded-full px-4 py-3 transition-all duration-500 ease-fluid sm:px-5",
            scrolled || open
              ? "bg-[#FCFCFA]/92 shadow-soft ring-1 ring-inset ring-ink/[0.06] backdrop-blur-2xl"
              : "bg-[#FCFCFA]/72 ring-1 ring-inset ring-ink/[0.04] backdrop-blur-xl",
          )}
        >
          <Link href="/" aria-label="HVACision AI home" className="shrink-0">
            <Logo />
          </Link>

          <nav aria-label="Primary" className="hidden items-center gap-1 md:flex">
            {NAV.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                aria-current={isActive(item.href) ? "page" : undefined}
                className={cn(
                  "rounded-full px-4 py-2 text-sm font-semibold transition-all duration-300 ease-fluid",
                  isActive(item.href) ? "bg-ink text-[#F6F5F1]" : "text-muted hover:bg-ink/[0.04] hover:text-ink",
                )}
              >
                {item.label}
              </Link>
            ))}
          </nav>

          <div className="hidden items-center gap-3 md:flex">
            {user ? (
              <>
                <span className="hidden items-center gap-2 rounded-full bg-white/70 px-3 py-2 text-xs font-semibold text-ink-soft ring-1 ring-inset ring-ink/[0.06] lg:inline-flex">
                  <span className="flex h-6 w-6 items-center justify-center rounded-full bg-brand-50 text-brand-700">
                    <Icon name="user" size={13} />
                  </span>
                  {user.name}
                </span>
                <Button variant="ghost" size="sm" icon="signOut" onClick={onSignOut}>
                  Sign out
                </Button>
              </>
            ) : (
              <span className="text-xs font-medium tracking-[0.02em] text-muted">Preliminary decision support</span>
            )}
          </div>

          <button
            type="button"
            className="inline-flex h-11 w-11 items-center justify-center rounded-full bg-white/80 text-ink ring-1 ring-inset ring-ink/[0.08] transition-all duration-300 ease-fluid hover:bg-white md:hidden"
            aria-label={open ? "Close menu" : "Open menu"}
            aria-expanded={open}
            aria-controls="mobile-nav"
            onClick={() => setOpen((v) => !v)}
          >
            <Icon name={open ? "close" : "menu"} size={18} />
          </button>
        </div>

        <div
          id="mobile-nav"
          className={cn(
            "mx-auto mt-3 max-w-7xl overflow-hidden rounded-[2rem] bg-[#FCFCFA]/95 shadow-float ring-1 ring-inset ring-ink/[0.06] backdrop-blur-2xl transition-all duration-500 ease-fluid md:hidden",
            open ? "max-h-96 opacity-100" : "pointer-events-none max-h-0 opacity-0",
          )}
        >
          <nav aria-label="Mobile" className="flex flex-col gap-1 p-3">
            {NAV.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                aria-current={isActive(item.href) ? "page" : undefined}
                className={cn(
                  "rounded-2xl px-4 py-3 text-sm font-semibold transition-colors",
                  isActive(item.href) ? "bg-ink text-[#F6F5F1]" : "text-ink-soft hover:bg-ink/[0.04]",
                )}
              >
                {item.label}
              </Link>
            ))}
            {user && (
              <div className="mt-2 flex items-center justify-between gap-3 border-t border-line px-2 pt-3">
                <span className="truncate text-xs font-semibold text-muted">{user.email}</span>
                <Button variant="ghost" size="sm" icon="signOut" onClick={onSignOut}>Sign out</Button>
              </div>
            )}
          </nav>
        </div>
      </header>

      <main id="main" className="mx-auto max-w-7xl overflow-x-hidden px-4 pb-16 pt-28 sm:px-6 sm:pt-32">
        {children}
      </main>

      <footer className="border-t border-line/80 bg-white/40">
        <div className="mx-auto grid max-w-7xl gap-10 px-4 py-14 sm:px-6 lg:grid-cols-[1.1fr_0.7fr_0.7fr]">
          <div>
            <Logo />
            <p className="mt-5 max-w-sm text-sm leading-relaxed text-muted">
              Traceable cooling-load analysis for early HVAC decisions. Every number is calculated, saved, and
              explained — never invented.
            </p>
            <p className="mt-5 text-[11px] font-medium tracking-[0.02em] text-muted/80">
              Preliminary decision support. Not a certified HVAC design.
            </p>
          </div>
          <div>
            <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-ink-soft">Product</p>
            <ul className="mt-4 space-y-3 text-sm text-muted">
              <li><Link href="/" className="transition-colors hover:text-ink">Workspace</Link></li>
              <li><Link href="/method" className="transition-colors hover:text-ink">Method &amp; limits</Link></li>
            </ul>
          </div>
          <div>
            <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-ink-soft">Principles</p>
            <ul className="mt-4 space-y-3 text-sm text-muted">
              <li className="flex items-center gap-2"><Icon name="check" size={14} className="text-brand-600" /> SI units throughout</li>
              <li className="flex items-center gap-2"><Icon name="check" size={14} className="text-brand-600" /> Sources on every input</li>
              <li className="flex items-center gap-2"><Icon name="check" size={14} className="text-brand-600" /> Grounded AI only</li>
            </ul>
          </div>
        </div>
        <div className="border-t border-line/80">
          <div className="mx-auto flex max-w-7xl flex-col gap-2 px-4 py-5 text-[11px] text-muted sm:flex-row sm:items-center sm:justify-between sm:px-6">
            <p>© {new Date().getFullYear()} HVACision AI. All rights reserved.</p>
            <p>Built for engineers who need numbers they can trust.</p>
          </div>
        </div>
      </footer>
    </div>
  );
}
