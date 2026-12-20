import type { Capacity } from "@/lib/types";
import { fmt } from "@/lib/format";
import { Icon } from "./Icons";
import { Alert, Badge, Card, Stat } from "./ui";

export function CapacityCard({ capacity }: { capacity: Capacity }) {
  if (!capacity.recommended) {
    return (
      <Card>
        <div className="mb-4 flex items-center gap-3">
          <span className="flex h-10 w-10 items-center justify-center rounded-2xl bg-accent-50 text-accent-600">
            <Icon name="gauge" size={19} />
          </span>
          <div>
            <h2 className="text-lg font-extrabold tracking-[-0.02em] text-ink">Capacity guidance</h2>
            <p className="text-xs text-muted">No defensible selection from the saved inputs.</p>
          </div>
        </div>
        <Alert tone="warning" title="A nominal size was not recommended">
          {capacity.reason ?? "No capacity recommendation is available."}
          <span className="mt-1 block">Review the validation notes and rerun after correcting the inputs.</span>
        </Alert>
      </Card>
    );
  }

  const range = capacity.capacity_range_kw ?? { min: 0, max: 0 };
  const flags = capacity.flags ?? [];

  return (
    <Card>
      <div className="mb-6 flex flex-wrap items-start justify-between gap-3">
        <div className="flex items-center gap-3">
          <span className="flex h-10 w-10 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">
            <Icon name="gauge" size={19} />
          </span>
          <div>
            <h2 className="text-lg font-extrabold tracking-[-0.02em] text-ink">Capacity guidance</h2>
            <p className="mt-0.5 text-xs text-muted">Based on the calculated load, never area alone.</p>
          </div>
        </div>
        <Badge tone="brand" icon="check">
          {fmt(capacity.selected_capacity_tr, 1)} TR nominal
        </Badge>
      </div>

      <div className="grid gap-3 sm:grid-cols-3">
        <Stat
          label="Recommended range"
          value={`${fmt(range.min)}–${fmt(range.max)}`}
          unit="kW"
          hint={`${fmt(capacity.capacity_range_tr?.min, 2)}–${fmt(capacity.capacity_range_tr?.max, 2)} TR`}
        />
        <Stat
          label="Selected nominal"
          value={fmt(capacity.selected_capacity_kw)}
          unit="kW"
          hint={`${fmt(capacity.selected_capacity_tr, 1)} TR standard step`}
        />
        <Stat
          label="Difference from load"
          value={fmt(capacity.difference_kw)}
          unit="kW"
          hint={`${fmt(capacity.difference_pct, 1)}% above the calculated load`}
        />
      </div>

      {flags.length > 0 && (
        <div className="mt-5">
          <Alert tone="warning" title="Review before selection">
            Flags: {flags.join(", ")}.
          </Alert>
        </div>
      )}

      <p className="mt-5 text-sm leading-relaxed text-ink-soft">{capacity.explanation}</p>

      <details className="group mt-5 border-t border-line pt-4">
        <summary className="flex cursor-pointer list-none items-center justify-between text-xs font-bold uppercase tracking-[0.14em] text-brand-700">
          Sizing assumptions
          <Icon name="chevron" size={14} className="transition-transform duration-500 ease-fluid group-open:rotate-90" />
        </summary>
        <ul className="mt-3 space-y-2 text-xs leading-relaxed text-muted">
          {(capacity.assumptions ?? []).map((item, index) => (
            <li key={index} className="flex gap-2">
              <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-brand-400" />
              {item}
            </li>
          ))}
        </ul>
      </details>
    </Card>
  );
}
