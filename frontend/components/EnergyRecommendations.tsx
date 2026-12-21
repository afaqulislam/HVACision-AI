import type { Recommendation } from "@/lib/types";
import { fmt } from "@/lib/format";
import { Icon } from "./Icons";
import { Badge, Card, EmptyState } from "./ui";

export function EnergyRecommendations({ items }: { items: Recommendation[] }) {
  return (
    <Card>
      <div className="mb-6 flex items-start justify-between gap-3">
        <div className="flex items-center gap-3">
          <span className="flex h-10 w-10 items-center justify-center rounded-2xl bg-success-50 text-success-600">
            <Icon name="spark" size={19} />
          </span>
          <div>
            <h2 className="text-lg font-extrabold tracking-[-0.02em] text-ink">Efficiency opportunities</h2>
            <p className="mt-0.5 text-xs text-muted">Ranked by contribution. No saving figures are claimed.</p>
          </div>
        </div>
        <Badge tone="success">{items.length} ranked</Badge>
      </div>

      {items.length === 0 ? (
        <EmptyState
          icon="spark"
          title="No measures to rank"
          description="No contributor was large enough to produce a ranked recommendation for this record."
        />
      ) : (
        <ol className="space-y-3">
          {items.map((item) => (
            <li
              key={item.id}
              className="flex gap-3 rounded-2xl bg-canvas/70 p-3 sm:p-4 ring-1 ring-inset ring-ink/[0.045]"
            >
              <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-ink text-xs font-extrabold text-white">
                {item.priority}
              </span>
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
                  <h3 className="text-sm font-extrabold text-ink">{item.recommendation_type}</h3>
                  <span className="text-[11px] font-bold text-brand-700">
                    {item.contributor_label} · {fmt(item.contribution_w)} W ({fmt(item.contribution_pct, 1)}%)
                  </span>
                </div>
                <p className="mt-1.5 text-xs leading-relaxed text-ink-soft">{item.description}</p>
              </div>
            </li>
          ))}
        </ol>
      )}
    </Card>
  );
}
