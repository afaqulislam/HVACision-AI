import { safePublicMessage } from "@/lib/api";
import type { Explanation } from "@/lib/types";
import { Icon, type IconName } from "./Icons";
import { Badge } from "./ui";

const STATUS: Record<string, { label: string; tone: "brand" | "neutral" | "warning" | "danger" }> = {
  "ai-grounded": { label: "AI · grounded", tone: "brand" },
  deterministic: { label: "Deterministic", tone: "neutral" },
  "deterministic-tool": { label: "Verification tool", tone: "neutral" },
  "ai-unavailable": { label: "AI unavailable", tone: "warning" },
  "guardrail-fallback": { label: "Guardrail fallback", tone: "warning" },
  error: { label: "Error", tone: "danger" },
};

const ROLE_ICON: Record<string, IconName> = {
  thermal: "thermometer",
  hvac: "wind",
  energy: "bolt",
  report: "file",
};

export function ExplanationCard({ explanation }: { explanation?: Explanation }) {
  if (!explanation) return null;
  const status = STATUS[explanation.status] ?? STATUS.deterministic;
  const icon = ROLE_ICON[explanation.role] ?? "spark";
  const message = safePublicMessage(explanation.message);

  return (
    <article className="flex h-full flex-col rounded-3xl bg-white/80 p-5 ring-1 ring-inset ring-ink/[0.06] backdrop-blur-xl transition-all duration-500 ease-fluid hover:-translate-y-1 hover:shadow-soft">
      <div className="mb-4 flex items-start justify-between gap-3">
        <span className="flex h-9 w-9 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">
          <Icon name={icon} size={17} />
        </span>
        <Badge tone={status.tone}>{status.label}</Badge>
      </div>
      <h3 className="text-sm font-extrabold tracking-[-0.01em] text-ink">{explanation.agent}</h3>
      <p className="mt-2 flex-1 text-xs leading-relaxed text-ink-soft">{explanation.text}</p>
      {message && (
        <p className="mt-3 border-t border-line pt-3 text-[11px] italic leading-relaxed text-muted">
          {message}
        </p>
      )}
    </article>
  );
}
