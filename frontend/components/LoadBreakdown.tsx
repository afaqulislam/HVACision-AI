"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { BreakdownItem } from "@/lib/types";
import { fmt } from "@/lib/format";
import { Icon } from "./Icons";
import { Badge, Card, EmptyState } from "./ui";

const COLORS: Record<string, string> = {
  roof: "#1F5C4E",
  walls: "#6A9E8E",
  window_solar: "#C47A2C",
  window_conduction: "#D89B63",
  people_sensible: "#8FA89E",
  people_latent: "#A89C8A",
  lighting: "#7E9C8D",
  equipment: "#5F6F67",
  ventilation_infiltration_sensible: "#9CAF9A",
  ventilation_infiltration_latent: "#B8A999",
};

export function LoadBreakdown({ items, totalW }: { items: BreakdownItem[]; totalW: number }) {
  const chartData = items.map((item) => ({
    name: item.label.replace(/ \(.*\)/, ""),
    watts: item.total_w,
    key: item.key,
  }));

  return (
    <Card>
      <div className="mb-6 flex flex-wrap items-start justify-between gap-3">
        <div className="flex items-center gap-3">
          <span className="flex h-10 w-10 items-center justify-center rounded-2xl bg-brand-50 text-brand-700">
            <Icon name="chart" size={19} />
          </span>
          <div>
            <h2 className="text-lg font-extrabold tracking-[-0.02em] text-ink">Load anatomy</h2>
            <p className="mt-0.5 text-xs text-muted">Contributor totals in watts, with method IDs.</p>
          </div>
        </div>
        <Badge tone="brand">{fmt(totalW)} W total</Badge>
      </div>

      {items.length === 0 ? (
        <EmptyState
          icon="chart"
          title="No contributors recorded"
          description="This saved assessment has no component breakdown to display."
        />
      ) : (
        <>
          <figure
            aria-label="Horizontal bar chart of cooling-load contributors in watts"
            className="scroll-slim h-[300px] w-full sm:h-[340px]"
          >
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData} layout="vertical" margin={{ left: 0, right: 24, top: 4, bottom: 4 }}>
                <CartesianGrid strokeDasharray="3 6" horizontal={false} stroke="#E6E4DE" />
                <XAxis
                  type="number"
                  tick={{ fontSize: 10, fill: "#6F7876" }}
                  tickFormatter={(value) => `${Math.round(value)}`}
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis
                  type="category"
                  dataKey="name"
                  width={112}
                  tick={{ fontSize: 10, fill: "#3F474A" }}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip
                  formatter={(value: number) => [`${fmt(value)} W`, "Heat gain"]}
                  contentStyle={{
                    borderRadius: 16,
                    border: "1px solid #E6E4DE",
                    boxShadow: "0 18px 45px rgba(24,26,27,0.10)",
                    fontSize: 12,
                  }}
                />
                <Bar dataKey="watts" radius={[0, 8, 8, 0]} barSize={16}>
                  {chartData.map((entry) => (
                    <Cell key={entry.key} fill={COLORS[entry.key] ?? "#1F5C4E"} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </figure>

          <div className="scroll-slim mt-6 overflow-x-auto">
            <table className="w-full min-w-[540px] text-left text-xs">
              <thead className="border-b border-line text-[10px] font-bold uppercase tracking-[0.14em] text-muted">
                <tr>
                  <th className="py-3 font-bold">Contributor</th>
                  <th className="py-3 text-right font-bold">Sensible W</th>
                  <th className="py-3 text-right font-bold">Latent W</th>
                  <th className="py-3 text-right font-bold">Total W</th>
                  <th className="py-3 text-right font-bold">Method</th>
                </tr>
              </thead>
              <tbody>
                {items.map((item) => (
                  <tr key={item.key} className="border-b border-line/70 last:border-0">
                    <td className="py-3 font-semibold text-ink">{item.label}</td>
                    <td className="py-3 text-right text-muted">{fmt(item.sensible_w)}</td>
                    <td className="py-3 text-right text-muted">{fmt(item.latent_w)}</td>
                    <td className="py-3 text-right font-bold text-brand-700">{fmt(item.total_w)}</td>
                    <td className="py-3 text-right font-mono text-[10px] text-muted">{item.method_id}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </Card>
  );
}
