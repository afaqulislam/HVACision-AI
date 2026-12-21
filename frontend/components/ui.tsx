"use client";

import { forwardRef, useEffect, useRef, type ButtonHTMLAttributes, type ReactNode } from "react";
import Link from "next/link";
import { BrandMark, Icon, type IconName } from "./Icons";

/* ── class merge ─────────────────────────────────────────────── */
export function cn(...values: (string | false | null | undefined)[]): string {
  return values.filter(Boolean).join(" ");
}

/* ── Brand / wordmark ────────────────────────────────────────── */
export function Logo({ compact = false }: { compact?: boolean }) {
  return (
    <span className="inline-flex items-center gap-3">
      <span className="relative flex h-10 w-10 items-center justify-center rounded-full bg-white shadow-soft ring-1 ring-inset ring-ink/[0.08]">
        <BrandMark className="h-6 w-6" />
      </span>
      {!compact && (
        <span className="leading-none">
          <span className="block text-[15px] font-extrabold tracking-[-0.03em] text-ink">
            HVACision
          </span>
          <span className="mt-1 block text-[9px] font-bold uppercase tracking-[0.26em] text-muted">
            Thermal intelligence
          </span>
        </span>
      )}
    </span>
  );
}

/* ── Button ──────────────────────────────────────────────────── */
type ButtonVariant = "primary" | "secondary" | "ghost" | "danger";
type ButtonSize = "sm" | "md" | "lg";

const BTN_VARIANT: Record<ButtonVariant, string> = {
  primary: "btn-primary",
  secondary: "btn-secondary",
  ghost: "btn-ghost",
  danger:
    "btn bg-danger-50 text-danger-700 ring-1 ring-inset ring-danger-600/10 hover:-translate-y-0.5 hover:bg-danger-600 hover:text-white",
};
const BTN_SIZE: Record<ButtonSize, string> = {
  sm: "px-4 py-2 text-[12px]",
  md: "px-6 py-3 text-sm",
  lg: "px-7 py-3.5 text-[15px]",
};

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  icon?: IconName;
  iconRight?: IconName;
}

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(function Button(
  { variant = "primary", size = "md", icon, iconRight, className, children, ...props },
  ref,
) {
  return (
    <button ref={ref} className={cn(BTN_VARIANT[variant], BTN_SIZE[size], className)} {...props}>
      {icon && <Icon name={icon} size={size === "sm" ? 15 : 17} />}
      {children}
      {iconRight && (
        <span className="ml-0.5 flex h-6 w-6 items-center justify-center rounded-full bg-current/10 transition-transform duration-500 ease-fluid group-hover:translate-x-0.5 group-hover:-translate-y-0.5">
          <Icon name={iconRight} size={13} />
        </span>
      )}
    </button>
  );
});

/* ── Link styled as button ───────────────────────────────────── */
export function ButtonLink({
  href,
  variant = "primary",
  size = "md",
  icon,
  iconRight,
  className,
  children,
  external,
}: {
  href: string;
  variant?: ButtonVariant;
  size?: ButtonSize;
  icon?: IconName;
  iconRight?: IconName;
  className?: string;
  children: ReactNode;
  external?: boolean;
}) {
  const cls = cn(BTN_VARIANT[variant], BTN_SIZE[size], "group", className);
  const inner = (
    <>
      {icon && <Icon name={icon} size={size === "sm" ? 15 : 17} />}
      {children}
      {iconRight && (
        <span className="ml-0.5 flex h-6 w-6 items-center justify-center rounded-full bg-current/10 transition-transform duration-500 ease-fluid group-hover:translate-x-0.5 group-hover:-translate-y-0.5">
          <Icon name={iconRight} size={13} />
        </span>
      )}
    </>
  );
  if (external) return <a href={href} className={cls} target="_blank" rel="noopener noreferrer">{inner}</a>;
  return <Link href={href} className={cls}>{inner}</Link>;
}

/* ── Badge ───────────────────────────────────────────────────── */
type BadgeTone = "brand" | "accent" | "success" | "danger" | "neutral" | "warning";

const BADGE_TONE: Record<BadgeTone, string> = {
  brand: "bg-brand-50 text-brand-700 ring-1 ring-inset ring-brand-600/10",
  accent: "bg-copper-50 text-copper-600 ring-1 ring-inset ring-copper-500/10",
  success: "bg-success-50 text-success-700 ring-1 ring-inset ring-success-600/10",
  danger: "bg-danger-50 text-danger-700 ring-1 ring-inset ring-danger-600/10",
  neutral: "bg-ink/[0.04] text-ink-soft ring-1 ring-inset ring-ink/[0.06]",
  warning: "bg-copper-50 text-copper-600 ring-1 ring-inset ring-copper-500/10",
};

export function Badge({
  children,
  tone = "neutral",
  icon,
  className,
}: { children: ReactNode; tone?: BadgeTone; icon?: IconName; className?: string }) {
  return (
    <span className={cn("badge", BADGE_TONE[tone], className)}>
      {icon && <Icon name={icon} size={12} />}
      {children}
    </span>
  );
}

/* ── Eyebrow / section label ─────────────────────────────────── */
export function Eyebrow({ children }: { children: ReactNode }) {
  return <p className="eyebrow">{children}</p>;
}

export function SectionHeading({
  eyebrow,
  title,
  description,
  align = "left",
}: {
  eyebrow?: string;
  title: ReactNode;
  description?: ReactNode;
  align?: "left" | "center";
}) {
  return (
    <div className={align === "center" ? "mx-auto max-w-2xl text-center" : "max-w-2xl"}>
      {eyebrow && <p className="section-title">{eyebrow}</p>}
      <h2 className={cn("mt-4 text-3xl font-semibold tracking-[-0.03em] text-ink sm:text-4xl font-display", eyebrow ? "" : "")}>
        {title}
      </h2>
      {description && <p className="mt-4 text-base leading-relaxed text-muted">{description}</p>}
    </div>
  );
}

/* ── Card / bezel shell ──────────────────────────────────────── */
export function Card({
  children,
  className,
  tone = "light",
  as: Tag = "div",
}: {
  children: ReactNode;
  className?: string;
  tone?: "light" | "dark" | "glass";
  as?: "div" | "section" | "article" | "aside";
}) {
  const toneCls = {
    light: "card",
    dark: "card-dark",
    glass: "rounded-[calc(2rem-0.375rem)] bg-white/70 p-6 shadow-soft ring-1 ring-inset ring-white/80 backdrop-blur-2xl",
  }[tone];
  return <Tag className={cn("min-w-0", toneCls, className)}>{children}</Tag>;
}

/* ── Stat tile ───────────────────────────────────────────────── */
export function Stat({
  label,
  value,
  unit,
  hint,
  tone = "light",
}: {
  label: string;
  value: string;
  unit?: string;
  hint?: string;
  tone?: "light" | "dark";
}) {
  const dark = tone === "dark";
  return (
    <div className={cn("rounded-3xl p-5", dark ? "bg-white/[0.06] ring-1 ring-inset ring-white/10" : "tile")}>
      <p className={cn("text-[10px] font-bold uppercase tracking-[0.18em]", dark ? "text-white/55" : "text-muted")}>
        {label}
      </p>
      <div className="mt-3 flex items-baseline gap-1.5">
        <span className={cn("text-3xl font-semibold tracking-[-0.04em] font-display", dark ? "text-white" : "text-ink")}>
          {value}
        </span>
        {unit && <span className={cn("text-sm font-bold", dark ? "text-white/60" : "text-muted")}>{unit}</span>}
      </div>
      {hint && <p className={cn("mt-2 text-xs leading-relaxed", dark ? "text-white/55" : "text-muted")}>{hint}</p>}
    </div>
  );
}

/* ── Alert ───────────────────────────────────────────────────── */
const ALERT_TONE = {
  info: { wrap: "bg-brand-50 text-brand-900 ring-brand-600/10", icon: "info" as IconName },
  success: { wrap: "bg-success-50 text-success-700 ring-success-600/10", icon: "check" as IconName },
  warning: { wrap: "bg-copper-50 text-copper-600 ring-copper-500/10", icon: "alert" as IconName },
  danger: { wrap: "bg-danger-50 text-danger-700 ring-danger-600/10", icon: "alert" as IconName },
};

export function Alert({
  tone = "info",
  title,
  children,
}: { tone?: keyof typeof ALERT_TONE; title?: string; children: ReactNode }) {
  const t = ALERT_TONE[tone];
  return (
    <div role={tone === "danger" ? "alert" : "status"} className={cn("flex gap-3 rounded-2xl p-4 text-sm ring-1 ring-inset", t.wrap)}>
      <Icon name={t.icon} size={18} className="mt-0.5 shrink-0" />
      <div className="min-w-0">
        {title && <p className="font-bold">{title}</p>}
        <div className={cn(title ? "mt-1" : "", "leading-relaxed")}>{children}</div>
      </div>
    </div>
  );
}

/* ── Empty state ─────────────────────────────────────────────── */
export function EmptyState({
  icon = "info",
  title,
  description,
  action,
}: { icon?: IconName; title: string; description?: string; action?: ReactNode }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-4xl bg-white/50 px-6 py-14 text-center ring-1 ring-inset ring-ink/[0.05]">
      <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-50 text-brand-700 ring-1 ring-inset ring-brand-600/10">
        <Icon name={icon} size={22} />
      </span>
      <h3 className="mt-5 text-base font-extrabold tracking-[-0.01em] text-ink">{title}</h3>
      {description && <p className="mt-2 max-w-sm text-sm leading-relaxed text-muted">{description}</p>}
      {action && <div className="mt-6">{action}</div>}
    </div>
  );
}

/* ── Skeleton ────────────────────────────────────────────────── */
export function Skeleton({ className }: { className?: string }) {
  return <div aria-hidden="true" className={cn("skeleton", className)} />;
}

export function Spinner({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" className={cn("h-5 w-5 animate-spin-slow", className)} aria-hidden="true">
      <circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" strokeWidth="1.5" className="opacity-20" />
      <path d="M12 3a9 9 0 0 1 9 9" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  );
}

/* ── Scroll reveal wrapper ───────────────────────────────────── */
export function Reveal({
  children,
  className,
  delay = 0,
}: { children: ReactNode; className?: string; delay?: number }) {
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const node = ref.current;
    if (!node) return;
    const show = () => node.classList.add("is-visible");
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduce) {
      show();
      return;
    }
    // Fallback: never leave content hidden if observer misses.
    const fallback = window.setTimeout(show, 900);
    const io = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            show();
            io.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.08, rootMargin: "0px 0px -20px 0px" },
    );
    io.observe(node);
    return () => {
      window.clearTimeout(fallback);
      io.disconnect();
    };
  }, []);

  return (
    <div ref={ref} className={cn("reveal", className)} style={delay ? { transitionDelay: `${delay}ms` } : undefined}>
      {children}
    </div>
  );
}
