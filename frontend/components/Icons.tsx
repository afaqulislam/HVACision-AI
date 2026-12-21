import type { SVGProps } from "react";

export type IconName =
  | "wind" | "bolt" | "layers" | "chart" | "download" | "arrowRight"
  | "arrowUpRight" | "check" | "alert" | "info" | "plus" | "trash"
  | "shield" | "building" | "clock" | "spark" | "user" | "signOut"
  | "chevron" | "refresh" | "external" | "menu" | "close" | "sun"
  | "thermometer" | "droplet" | "file" | "grid" | "question" | "gauge" | "send";

const paths: Record<IconName, React.ReactNode> = {
  wind: <><path d="M4 8h10a2 2 0 1 0-2-2" /><path d="M3 12h14a2 2 0 1 1-2 2" /><path d="M5 16h7" /></>,
  bolt: <path d="M13 2 4 14h7l-1 8 10-12h-7z" />,
  layers: <><path d="m12 3 8 4.5-8 4.5L4 7.5 12 3Z" /><path d="m4 12 8 4.5 8-4.5" /><path d="m4 16.5 8 4.5 8-4.5" /></>,
  chart: <><path d="M4 20V10" /><path d="M10 20V4" /><path d="M16 20v-7" /><path d="M22 20v-11" /></>,
  download: <><path d="M12 3v12" /><path d="m7 10 5 5 5-5" /><path d="M4 20h16" /></>,
  arrowRight: <><path d="M4 12h16" /><path d="m13 6 6 6-6 6" /></>,
  arrowUpRight: <><path d="M7 17 17 7" /><path d="M7 7h10v10" /></>,
  check: <><path d="M20 6 9 17l-5-5" /></>,
  alert: <><path d="M12 8v5" /><path d="M12 16h.01" /><path d="m10.3 4.5-7.4 12.8A2 2 0 0 0 4.6 20h14.8a2 2 0 0 0 1.7-2.7l-7.4-12.8a2 2 0 0 0-3.4 0Z" /></>,
  info: <><circle cx="12" cy="12" r="9" /><path d="M12 16v-4" /><path d="M12 8h.01" /></>,
  plus: <><path d="M12 5v14" /><path d="M5 12h14" /></>,
  trash: <><path d="M4 7h16" /><path d="M9 7V5h6v2" /><path d="M7 7l1 12h8l1-12" /></>,
  shield: <><path d="M12 3 20 6v5c0 5.2-3.4 8.4-8 10-4.6-1.6-8-4.8-8-10V6l8-3Z" /><path d="m9 12 2 2 4-5" /></>,
  building: <><path d="M5 21V7l7-4 7 4v14" /><path d="M9 21v-6h6v6" /><path d="M9 9h.01M15 9h.01M9 13h.01M15 13h.01" /></>,
  clock: <><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 3" /></>,
  spark: <><path d="M12 3v4" /><path d="M12 17v4" /><path d="M3 12h4" /><path d="M17 12h4" /><path d="m6.5 6.5 2.8 2.8" /><path d="m14.7 14.7 2.8 2.8" /><path d="m17.5 6.5-2.8 2.8" /><path d="m9.3 14.7-2.8 2.8" /></>,
  user: <><circle cx="12" cy="8" r="3.5" /><path d="M4 20a8 8 0 0 1 16 0" /></>,
  signOut: <><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" /><path d="M16 17l5-5-5-5" /><path d="M21 12H9" /></>,
  chevron: <path d="m9 6 6 6-6 6" />,
  refresh: <><path d="M20 12a8 8 0 1 1-2.3-5.7" /><path d="M20 4v5h-5" /></>,
  external: <><path d="M15 3h6v6" /><path d="M10 14 21 3" /><path d="M21 14v5a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5" /></>,
  menu: <><path d="M4 7h16" /><path d="M4 12h16" /><path d="M4 17h16" /></>,
  close: <><path d="M6 6l12 12" /><path d="M18 6 6 18" /></>,
  sun: <><circle cx="12" cy="12" r="4" /><path d="M12 2v2.5M12 19.5V22M4.2 4.2l1.8 1.8M18 18l1.8 1.8M2 12h2.5M19.5 12H22M4.2 19.8 6 18M18 6l1.8-1.8" /></>,
  thermometer: <><path d="M14 14.76V5a2 2 0 1 0-4 0v9.76a4 4 0 1 0 4 0Z" /><path d="M10 9h4" /></>,
  droplet: <path d="M12 3s-6 6.4-6 10a6 6 0 0 0 12 0c0-3.6-6-10-6-10Z" />,
  file: <><path d="M14 2H7a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V7z" /><path d="M14 2v5h5" /><path d="M9 13h6M9 17h4" /></>,
  grid: <><rect x="3" y="3" width="7.5" height="7.5" rx="1.5" /><rect x="13.5" y="3" width="7.5" height="7.5" rx="1.5" /><rect x="3" y="13.5" width="7.5" height="7.5" rx="1.5" /><rect x="13.5" y="13.5" width="7.5" height="7.5" rx="1.5" /></>,
  question: <><circle cx="12" cy="12" r="9" /><path d="M9.5 9a2.8 2.8 0 0 1 5.1 1.5c0 1.8-2.6 2.2-2.6 4" /><path d="M12 17h.01" /></>,
  gauge: <><path d="M12 14a2 2 0 1 0 0 4 2 2 0 0 0 0-4Z" /><path d="m13.5 14.5 3-3" /><path d="M4 18a8 8 0 1 1 16 0" /></>,
  send: <><path d="M22 2 11 13" /><path d="M22 2 15 22l-4-9-9-4 20-7Z" /></>,
};

export function Icon({
  name,
  size = 20,
  className = "",
  ...props
}: { name: IconName; size?: number; className?: string } & SVGProps<SVGSVGElement>) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.5}
      strokeLinecap="round"
      strokeLinejoin="round"
      className={`shrink-0 ${className}`}
      aria-hidden="true"
      {...props}
    >
      {paths[name]}
    </svg>
  );
}

/** Brand mark: a measured air/thermal ring with a precise cut. */
export function BrandMark({ className = "h-8 w-8" }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" className={className} aria-hidden="true">
      <defs>
        <linearGradient id="hm" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#1F5C4E" />
          <stop offset="100%" stopColor="#3D7F6D" />
        </linearGradient>
      </defs>
      <circle cx="16" cy="16" r="13" fill="none" stroke="url(#hm)" strokeWidth="1.5" />
      <path d="M9 20c2.2-2.2 4.4-3.3 7-3.3s4.8 1.1 7 3.3" fill="none" stroke="#181A1B" strokeWidth="1.4" strokeLinecap="round" />
      <path d="M10 13.5c1.8-1.8 3.8-2.7 6-2.7s4.2.9 6 2.7" fill="none" stroke="#1F5C4E" strokeWidth="1.4" strokeLinecap="round" opacity="0.7" />
      <circle cx="16" cy="9" r="1.2" fill="#C47A2C" />
    </svg>
  );
}
