"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import type { AuthUser } from "@/lib/api";
import { Icon } from "./Icons";
import { Badge, Button, Logo } from "./ui";

function NavLink({ href, label, onClick }: { href: string; label: string; onClick?: () => void }) {
  const pathname = usePathname();
  const active = pathname === href || (href !== "/" && pathname.startsWith(href));
  return (
    <Link
      href={href}
      onClick={onClick}
      aria-current={active ? "page" : undefined}
      className={`rounded-full px-4 py-2 text-xs font-bold transition-all duration-500 ease-fluid ${
        active ? "bg-ink text-white shadow-soft" : "text-ink-soft hover:bg-ink/[0.05] hover:text-ink"
      }`}
    >
      {label}
    </Link>
  );
}

export function Shell({
  children,
  user,
  onSignOut,
}: {
  children: React.ReactNode;
  user?: AuthUser | null;
  onSignOut?: () => void;
}) {
  const [open, setOpen] = useState(false);

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpen(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  return (
    <div className="flex min-h-[100dvh] flex-col">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-[70] focus:rounded-full focus:bg-ink focus:px-4 focus:py-2 focus:text-xs focus:font-bold focus:text-white"
      >
        Skip to content
      </a>

      <header className="fixed inset-x-0 top-0 z-40 px-4 pt-4 sm:pt-5">
        <div className="mx-auto flex w-full max-w-6xl items-center justify-between gap-3 rounded-full bg-white/75 px-3 py-2 shadow-float ring-1 ring-inset ring-white/80 backdrop-blur-2xl sm:px-4">
          <Link href="/" className="shrink-0 rounded-full" aria-label="HVACision AI home">
            <Logo compact />
          </Link>

          <nav aria-label="Primary" className="hidden items-center gap-1 md:flex">
            <NavLink href="/" label="Overview" />
            <NavLink href="/method" label="Method" />
          </nav>

          <div className="flex items-center gap-2">
            <Badge tone="brand" className="hidden lg:inline-flex" icon="wind">
              SI units
            </Badge>
            {user ? (
              <>
                <span className="hidden max-w-[180px] truncate text-xs font-semibold text-muted xl:block">
                  {user.email}
                </span>
                <Button
                  variant="ghost"
                  size="sm"
                  icon="logout"
                  onClick={onSignOut}
                  aria-label="Sign out"
                >
                  Sign out
                </Button>
              </>
            ) : (
              <Link
                href="/#get-started"
                className="inline-flex items-center gap-2 rounded-full bg-brand-600 px-4 py-2 text-xs font-bold text-white shadow-glow transition-all duration-500 ease-fluid hover:-translate-y-0.5 hover:bg-brand-700"
              >
                <Icon name="arrowRight" size={14} />
                Get started
              </Link>
            )}

            <button
              type="button"
              onClick={() => setOpen((value) => !value)}
              aria-label={open ? "Close menu" : "Open menu"}
              aria-expanded={open}
              className="relative flex h-10 w-10 items-center justify-center rounded-full bg-ink/[0.04] text-ink transition-colors duration-300 hover:bg-ink/[0.08] md:hidden"
            >
              <span
                className={`absolute h-px w-4 bg-current transition-all duration-500 ease-fluid ${
                  open ? "rotate-45" : "-translate-y-1"
                }`}
              />
              <span
                className={`absolute h-px w-4 bg-current transition-all duration-500 ease-fluid ${
                  open ? "-rotate-45" : "translate-y-1"
                }`}
              />
            </button>
          </div>
        </div>
      </header>

      {open && (
        <div
          className="fixed inset-0 z-50 flex flex-col bg-ink/85 px-6 pb-10 pt-28 backdrop-blur-3xl md:hidden"
          role="dialog"
          aria-modal="true"
          aria-label="Navigation menu"
        >
          <nav aria-label="Mobile" className="flex flex-col gap-2">
            {[
              { href: "/", label: "Overview", delay: 75 },
              { href: "/method", label: "Method", delay: 120 },
              { href: "/#get-started", label: "Get started", delay: 165 },
            ].map((item) => (
              <Link
                key={item.label}
                href={item.href}
                onClick={() => setOpen(false)}
                style={{ transitionDelay: `${item.delay}ms` }}
                className="translate-y-12 opacity-0 animate-fade-up text-3xl font-extrabold tracking-[-0.04em] text-white"
              >
                {item.label}
              </Link>
            ))}
          </nav>
          <p className="mt-auto text-xs leading-relaxed text-white/60">
            Preliminary decision support only. Not certified HVAC design.
          </p>
        </div>
      )}

      <main id="main" className="mx-auto w-full max-w-6xl flex-1 px-4 pb-16 pt-28 sm:pt-32">
        {children}
      </main>

      <footer className="border-t border-line/80 bg-white/60">
        <div className="mx-auto grid max-w-6xl gap-8 px-4 py-12 sm:grid-cols-2 lg:grid-cols-4">
          <div className="lg:col-span-2">
            <Logo />
            <p className="mt-4 max-w-md text-xs leading-relaxed text-muted">
              A traceable cooling-load engine with grounded AI explanations. Built for preliminary
              decisions, never as a substitute for a qualified mechanical engineer.
            </p>
          </div>
          <div>
            <p className="section-title mb-3">Product</p>
            <ul className="space-y-2 text-xs font-medium text-muted">
              <li><Link className="hover:text-brand-600" href="/">Overview</Link></li>
              <li><Link className="hover:text-brand-600" href="/method">Method &amp; limits</Link></li>
              <li><Link className="hover:text-brand-600" href="/#get-started">Get started</Link></li>
            </ul>
          </div>
          <div>
            <p className="section-title mb-3">Trust</p>
            <ul className="space-y-2 text-xs font-medium text-muted">
              <li>Deterministic engineering engine</li>
              <li>Grounded AI, no invented numbers</li>
              <li>Private, per-account projects</li>
              <li>SI units by default</li>
            </ul>
          </div>
        </div>
        <div className="border-t border-line/70 px-4 py-5">
          <p className="mx-auto max-w-6xl text-[11px] leading-relaxed text-muted">
            <strong className="text-ink">Preliminary decision support only.</strong> HVACision AI uses
            documented simplified calculations and labelled demonstration assumptions. It does not
            replace a qualified mechanical engineer, certified HVAC design or a complete professional
            load calculation, and makes no ASHRAE or ACCA compliance claim.
          </p>
        </div>
      </footer>
    </div>
  );
}
