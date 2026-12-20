import { fmt, friendlyKey, sourceTone } from "@/lib/format";
import { Icon } from "./Icons";
import { Badge, Card } from "./ui";

export function InputsTable({ snapshot }: { snapshot: Record<string, unknown> }) {
  const sources = (snapshot.input_sources ?? {}) as Record<string, string>;
  const rows = Object.entries(snapshot).filter(([key]) => key !== "input_sources");

  return (
    <Card>
      <div className="mb-6 flex items-center gap-3">
        <span className="flex h-10 w-10 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">
          <Icon name="file" size={19} />
        </span>
        <div>
          <h2 className="text-lg font-extrabold tracking-[-0.02em] text-ink">Saved inputs &amp; sources</h2>
          <p className="mt-0.5 text-xs text-muted">One source label per value. Nothing is filled in silently.</p>
        </div>
      </div>

      <div className="scroll-slim overflow-x-auto">
        <table className="w-full min-w-[500px] text-left text-xs">
          <thead className="border-b border-line text-[10px] font-bold uppercase tracking-[0.14em] text-muted">
            <tr>
              <th className="py-3 font-bold">Input</th>
              <th className="py-3 font-bold">Value</th>
              <th className="py-3 text-right font-bold">Source</th>
            </tr>
          </thead>
          <tbody>
            {rows.map(([key, value]) => {
              const source = sources[key] ?? "assumed";
              const display =
                value === null || value === undefined
                  ? "not provided"
                  : typeof value === "number"
                    ? fmt(value)
                    : String(value);
              return (
                <tr key={key} className="border-b border-line/70 last:border-0">
                  <td className="py-3 font-semibold text-ink">{friendlyKey(key)}</td>
                  <td className="py-3 text-muted">{display}</td>
                  <td className="py-3 text-right">
                    <Badge tone={sourceTone(source)}>{source}</Badge>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </Card>
  );
}
