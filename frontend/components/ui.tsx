"use client";

import Image from "next/image";
import { useEffect, useRef, useState } from "react";
import type { ButtonHTMLAttributes, HTMLAttributes, ReactNode } from "react";
import { Icon, type IconName } from "./Icons";

export function cn(...values: (string | false | null | undefined)[]): string {
  return values.filter(Boolean).join(" ");
}

export function Logo({ compact = false }: { compact?: boolean }) {
  return (
    <span className="inline-flex items-center gap-3">
      <Image
        src="/brand/hvacision-mark.svg"
        alt=""
        width={compact ? 36 : 44}
        height={compact ? 36 : 44}
        unoptimized
        priority
        className="shrink-0 drop-shadow-[0_6px_14px_rgba(7,28,51,0.18)]"
      />
      {!compact && (
        <span className="flex flex-col leading-none">
          <span className="text-[15px] font-extrabold tracking-[-0.03em] text-ink">
            HVACision <span className="text-brand-600">AI</span>
          </span>
          <span className="mt-1 text-[9px] font-bold uppercase tracking-[0.18em] text-muted">
            Cooling-load intelligence
          </span>
        </span>
      )}
    </span>
  );
}

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "secondary" | "ghost";
  size?: "sm" | "md";
  icon?: IconName;
  trailing?: IconName;
};

export function Button({
  variant = "primary",
  size = "md",
  icon,
  trailing,
  className,
  children,
  ...props
}: ButtonProps) {
  const variants = {
    primary: "btn-primary",
    secondary: "btn-secondary",
    ghost: "btn-ghost",
  } as const;
  const sizes = {
    sm: "px-4 py-2 text-xs",
    md: "px-6 py-3 text-sm",
  } as const;

  return (
    <button className={cn(variants[variant], sizes[size], "group", className)} {...props}>
      {icon && <Icon name={icon} size={size === "sm" ? 14 : 17} />}
      <span>{children}</span>
      {trailing && (
        <span
          className={`flex h-7 w-7 items-center justify-center rounded-full transition-transform duration-500 ease-spring group-hover:translate-x-1 group-hover:-translate-y-px group-hover:scale-105 ${
            variant === "primary" ? "bg-white/15" : "bg-ink/[0.06]"
          }`}
        >
          <Icon name={trailing} size={size === "sm" ? 13 : 15} />
        </span>
      )}
    </button>
  );
}

export function ButtonLink({
  href,
  variant = "primary",
  size = "md",
  icon,
  trailing,
  className,
  children,
  ...props
}: {
  href: string;
  variant?: "primary" | "secondary" | "ghost";
  size?: "sm" | "md";
  icon?: IconName;
  trailing?: IconName;
  className?: string;
  children: ReactNode;
} & Omit<React.AnchorHTMLAttributes<HTMLAnchorElement>, "href" | "className" | "children">) {
  const variants = { primary: "btn-primary", secondary: "btn-secondary", ghost: "btn-ghost" } as const;
  const sizes = { sm: "px-4 py-2 text-xs", md: "px-6 py-3 text-sm" } as const;
  return (
    <a className={cn(variants[variant], sizes[size], "group", className)} href={href} {...props}>
      {icon && <Icon name={icon} size={size === "sm" ? 14 : 17} />}
      <span>{children}</span>
      {trailing && (
        <span
          className={`flex h-7 w-7 items-center justify-center rounded-full transition-transform duration-500 ease-spring group-hover:translate-x-1 group-hover:-translate-y-px group-hover:scale-105 ${
            variant === "primary" ? "bg-white/15" : "bg-ink/[0.06]"
          }`}
        >
          <Icon name={trailing} size={size === "sm" ? 13 : 15} />
        </span>
      )}
    </a>
  );
}

type Tone = "brand" | "neutral" | "success" | "warning" | "danger";

const badgeTones: Record<Tone, string> = {
  brand: "bg-brand-50 text-brand-700 ring-1 ring-inset ring-brand-100",
  neutral: "bg-ink/[0.045] text-ink-soft ring-1 ring-inset ring-ink/[0.06]",
  success: "bg-success-50 text-success-700 ring-1 ring-inset ring-emerald-100",
  warning: "bg-accent-50 text-accent-600 ring-1 ring-inset ring-amber-100",
  danger: "bg-danger-50 text-danger-700 ring-1 ring-inset ring-red-100",
};

export function Badge({
  tone = "neutral",
  icon,
  children,
  className,
}: {
  tone?: Tone;
  icon?: IconName;
  children: ReactNode;
  className?: string;
}) {
  return (
    <span className={cn("badge", badgeTones[tone], className)}>
      {icon && <Icon name={icon} size={12} />}
      {children}
    </span>
  );
}

export function Eyebrow({ children }: { children: ReactNode }) {
  return <span className="eyebrow">{children}</span>;
}

export function SectionHeading({
  eyebrow,
  title,
  description,
  action,
  className,
}: {
  eyebrow?: string;
  title: string;
  description?: string;
  action?: ReactNode;
  className?: string;
}) {
  return (
    <div className={cn("mb-6 flex flex-wrap items-end justify-between gap-4", className)}>
      <div className="max-w-2xl">
        {eyebrow && <p className="section-title mb-2">{eyebrow}</p>}
        <h2 className="text-2xl font-extrabold tracking-[-0.03em] text-ink sm:text-3xl">{title}</h2>
        {description && <p className="mt-2 text-sm leading-relaxed text-muted">{description}</p>}
      </div>
      {action}
    </div>
  );
}

export function Card({
  children,
  tone = "default",
  className,
  padded = true,
  ...props
}: HTMLAttributes<HTMLDivElement> & {
  children: ReactNode;
  tone?: "default" | "dark" | "plain";
  padded?: boolean;
}) {
  return (
    <div className="bezel">
      <div
        className={cn(
          tone === "default" && "card",
          tone === "dark" && "card-dark",
          tone === "plain" && "rounded-4xl bg-white/60",
          !padded && "p-0",
          className,
        )}
        {...props}
      >
        {children}
      </div>
    </div>
  );
}

export function Stat({
  label,
  value,
  unit,
  hint,
  tone = "default",
}: {
  label: string;
  value: string;
  unit?: string;
  hint?: string;
  tone?: "default" | "dark";
}) {
  return (
    <div className={tone === "dark" ? "relative z-10" : "tile"}>
      <span
        className={cn(
          "text-[10px] font-bold uppercase tracking-[0.16em]",
          tone === "dark" ? "text-cyan-300/80" : "text-muted",
        )}
      >
        {label}
      </span>
      <div className="mt-2 flex items-baseline gap-1.5">
        <strong
          className={cn(
            "text-2xl font-extrabold tracking-[-0.04em] sm:text-3xl",
            tone === "dark" ? "text-white" : "text-ink",
          )}
        >
          {value}
        </strong>
        {unit && (
          <span className={cn("text-xs font-semibold", tone === "dark" ? "text-cyan-300" : "text-muted")}>
            {unit}
          </span>
        )}
      </div>
      {hint && (
        <p className={cn("mt-1 text-[11px]", tone === "dark" ? "text-white/60" : "text-muted")}>{hint}</p>
      )}
    </div>
  );
}

const alertTones: Record<Tone, string> = {
  brand: "bg-brand-50 text-brand-700 ring-brand-100",
  neutral: "bg-white text-ink-soft ring-ink/[0.06]",
  success: "bg-success-50 text-success-700 ring-emerald-100",
  warning: "bg-accent-50 text-accent-600 ring-amber-100",
  danger: "bg-danger-50 text-danger-700 ring-red-100",
};

export function Alert({
  tone = "brand",
  title,
  children,
  role,
}: {
  tone?: Tone;
  title: string;
  children?: ReactNode;
  role?: "status" | "alert";
}) {
  const icon: IconName =
    tone === "success" ? "check" : tone === "danger" || tone === "warning" ? "alert" : "spark";
  return (
    <div
      role={role ?? (tone === "danger" ? "alert" : "status")}
      className={cn("rounded-2xl p-4 text-sm ring-1 ring-inset", alertTones[tone])}
    >
      <div className="flex items-start gap-3">
        <span className="mt-0.5 shrink-0">
          <Icon name={icon} size={17} />
        </span>
        <div className="min-w-0">
          <p className="font-bold">{title}</p>
          {children && <div className="mt-1 text-xs leading-relaxed opacity-90">{children}</div>}
        </div>
      </div>
    </div>
  );
}

export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon: IconName;
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-col items-center rounded-2xl border border-dashed border-line bg-canvas/50 px-6 py-12 text-center">
      <span className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">
        <Icon name={icon} size={22} />
      </span>
      <p className="text-sm font-bold text-ink">{title}</p>
      <p className="mt-1 max-w-sm text-xs leading-relaxed text-muted">{description}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={cn("skeleton", className)} aria-hidden="true" />;
}

export function Spinner({ className }: { className?: string }) {
  return (
    <span
      className={cn(
        "inline-block h-4 w-4 animate-spin-slow rounded-full border-2 border-current border-r-transparent",
        className,
      )}
      aria-hidden="true"
    />
  );
}

export function Reveal({
  children,
  delay = 0,
  className,
}: {
  children: ReactNode;
  delay?: number;
  className?: string;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    const element = ref.current;
    if (!element) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      setVisible(true);
      return;
    }
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          setVisible(true);
          observer.disconnect();
        }
      },
      { threshold: 0.08, rootMargin: "0px 0px -40px 0px" },
    );
    observer.observe(element);
    return () => observer.disconnect();
  }, []);

  return (
    <div
      ref={ref}
      className={cn("reveal", visible && "is-visible", className)}
      style={{ transitionDelay: `${delay}ms` }}
    >
      {children}
    </div>
  );
}
