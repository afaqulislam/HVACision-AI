"use client";

import { cn } from "./ui";

interface FieldProps {
  label: string;
  name: string;
  value: string | number;
  onChange: (name: string, value: string) => void;
  unit?: string;
  type?: "number" | "text";
  options?: { value: string; label: string }[];
  source: string;
  onSourceChange: (name: string, value: string) => void;
  sourceLabels: string[];
  required?: boolean;
  hint?: string;
}

export function Field({
  label,
  name,
  value,
  onChange,
  unit,
  type = "number",
  options,
  source,
  onSourceChange,
  sourceLabels,
  required,
  hint,
}: FieldProps) {
  const fieldId = `field-${name}`;
  const hintId = hint ? `${fieldId}-hint` : undefined;

  return (
    <div className="min-w-0">
      <label className="label" htmlFor={fieldId}>
        {label} {required && <span className="text-copper-500">*</span>}
      </label>

      <div className="relative">
        {options ? (
          <select
            id={fieldId}
            className="input appearance-none pr-10"
            value={String(value)}
            aria-describedby={hintId}
            onChange={(event) => onChange(name, event.target.value)}
          >
            <option value="">Select…</option>
            {options.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        ) : (
          <input
            id={fieldId}
            className={cn("input", unit && "pr-20")}
            type={type}
            inputMode={type === "number" ? "decimal" : undefined}
            value={String(value)}
            aria-describedby={hintId}
            onChange={(event) => onChange(name, event.target.value)}
          />
        )}

        {!options && unit && (
          <span className="pointer-events-none absolute right-4 top-1/2 -translate-y-1/2 rounded-full bg-white/80 px-2 py-1 text-[10px] font-bold uppercase tracking-wide text-muted ring-1 ring-inset ring-ink/[0.06]">
            {unit}
          </span>
        )}

        {options && (
          <span className="pointer-events-none absolute right-4 top-1/2 h-1.5 w-1.5 -translate-y-1/2 rotate-45 border-b border-r border-muted" />
        )}
      </div>

      <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
        <span id={hintId} className="text-[11px] leading-snug text-muted">
          {hint ?? "\u00A0"}
        </span>
        <label className="flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-[0.1em] text-muted">
          <span className="sr-only">Source for {label}</span>
          <select
            aria-label={`Source for ${label}`}
            className="rounded-full bg-transparent px-1 py-0.5 text-[10px] font-bold uppercase tracking-[0.1em] text-brand-700 outline-none transition-colors hover:bg-brand-50 focus-visible:bg-brand-50"
            value={source}
            onChange={(event) => onSourceChange(name, event.target.value)}
          >
            {sourceLabels.map((labelText) => (
              <option key={labelText} value={labelText}>
                {labelText}
              </option>
            ))}
          </select>
        </label>
      </div>
    </div>
  );
}
