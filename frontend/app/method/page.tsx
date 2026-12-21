"use client";

import { useEffect, useState } from "react";
import { Shell } from "@/components/Shell";
import { api, setAccessToken, type AuthUser } from "@/lib/api";
import { Icon } from "@/components/Icons";
import { Alert, Badge, ButtonLink, Card, Reveal } from "@/components/ui";

export default function MethodPage() {
  const [user, setUser] = useState<AuthUser | null>(null);

  useEffect(() => {
    api.me().then(setUser).catch(() => setUser(null));
  }, []);

  const signOut = async () => {
    await api.logout().catch(() => undefined);
    setAccessToken(null);
    setUser(null);
  };

  return (
    <Shell user={user} onSignOut={signOut}>
      <section className="rounded-5xl bg-ink px-6 py-10 text-white shadow-float sm:px-10 sm:py-14">
        <div className="max-w-3xl">
          <p className="text-[10px] font-extrabold uppercase tracking-[0.2em] text-cyan-300">Method &amp; limits</p>
          <h1 className="mt-5 text-4xl font-extrabold leading-[1.08] tracking-[-0.05em] sm:text-5xl">
            Clarity about what the numbers mean.
          </h1>
          <p className="mt-5 text-sm leading-relaxed text-white/70 sm:text-base">
            HVACision AI uses a documented simplified steady-state heat-balance method for one room.
            It is designed for early screening and comparison — not for stamped construction documents.
          </p>
          <div className="mt-7 flex flex-wrap gap-2">
            <Badge tone="neutral" className="!bg-white/10 !text-white/85 !ring-white/15">Method SS-UA-SOLAIR</Badge>
            <Badge tone="neutral" className="!bg-white/10 !text-white/85 !ring-white/15">SI base units</Badge>
            <Badge tone="neutral" className="!bg-white/10 !text-white/85 !ring-white/15">1 TR = 3.517 kW</Badge>
          </div>
        </div>
      </section>

      <section className="mt-12">
        <Reveal>
          <Alert tone="warning" title="Preliminary decision support only">
            The calculations use labelled demonstration assumptions. A qualified mechanical engineer must
            review the method, inputs and outputs before this tool is used for real design. No ASHRAE or
            ACCA compliance is claimed.
          </Alert>
        </Reveal>
      </section>

      <section className="mt-12 grid gap-5 lg:grid-cols-2">
        <Reveal>
          <Card className="h-full p-6 sm:p-8">
            <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">
              <Icon name="layers" size={20} />
            </span>
            <h2 className="mt-5 text-xl font-extrabold tracking-[-0.03em] text-ink">How the load is built</h2>
            <p className="mt-2 text-sm leading-relaxed text-muted">
              Sensible and latent gains are calculated separately, then aggregated. Each contributor keeps
              its own method ID so the report can be audited line by line.
            </p>
            <ul className="mt-5 space-y-3 text-sm">
              {[
                ["Envelope", "U × A × ΔT for opaque walls and roof; SHGC × area × solar factor for glazing."],
                ["People", "Sensible and latent gains per occupant, never a single blended figure."],
                ["Lighting & equipment", "Installed watts multiplied by the documented use factor."],
                ["Air exchange", "Ventilation and infiltration only when a rate and moisture condition are provided."],
              ].map(([title, body]) => (
                <li key={title} className="rounded-2xl bg-canvas/70 p-4 ring-1 ring-inset ring-ink/[0.045]">
                  <p className="text-xs font-extrabold uppercase tracking-[0.12em] text-brand-700">{title}</p>
                  <p className="mt-1.5 text-xs leading-relaxed text-ink-soft">{body}</p>
                </li>
              ))}
            </ul>
          </Card>
        </Reveal>

        <Reveal delay={80}>
          <Card className="h-full p-6 sm:p-8">
            <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-cyan-500/10 text-cyan-600">
              <Icon name="shield" size={20} />
            </span>
            <h2 className="mt-5 text-xl font-extrabold tracking-[-0.03em] text-ink">What the engine will not do</h2>
            <p className="mt-2 text-sm leading-relaxed text-muted">
              Guardrails are part of the product, not an afterthought. Missing information stays missing.
            </p>
            <ul className="mt-5 space-y-3">
              {[
                "Invent a value for a required field",
                "Size capacity from floor area alone",
                "Let a language model change a saved number",
                "Claim code compliance or replace engineer judgement",
                "Hide assumptions, omissions or source labels",
              ].map((item) => (
                <li key={item} className="flex items-start gap-3 text-sm text-ink-soft">
                  <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-danger-50 text-danger-600">
                    <Icon name="close" size={12} />
                  </span>
                  {item}
                </li>
              ))}
            </ul>
          </Card>
        </Reveal>
      </section>

      <section className="mt-12">
        <Reveal>
          <Card tone="dark" className="p-7 sm:p-10">
            <div className="relative z-10 grid gap-8 lg:grid-cols-[0.9fr_1.1fr]">
              <div>
                <p className="text-[10px] font-extrabold uppercase tracking-[0.2em] text-cyan-300">Capacity logic</p>
                <h2 className="mt-3 text-2xl font-extrabold tracking-[-0.04em] sm:text-3xl">A range first. A nominal step second.</h2>
                <p className="mt-3 text-sm leading-relaxed text-white/65">
                  The engine converts the total load to kW and tons of refrigeration, applies a documented
                  safety margin and maps the result to the nearest standard nominal step. Oversizing and
                  undersizing flags are shown, not hidden.
                </p>
              </div>
              <div className="grid gap-3 sm:grid-cols-2">
                {[
                  { title: "Load reference", text: "8619.62 W" },
                  { title: "Converted", text: "8.62 kW · 2.45 TR" },
                  { title: "Margin", text: "+10% documented" },
                  { title: "Selection", text: "3.0 TR nominal step" },
                ].map((item) => (
                  <div key={item.title} className="rounded-2xl bg-white/[0.06] p-4 ring-1 ring-inset ring-white/10">
                    <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-cyan-300/80">{item.title}</p>
                    <p className="mt-2 text-lg font-extrabold tracking-[-0.03em]">{item.text}</p>
                  </div>
                ))}
              </div>
            </div>
          </Card>
        </Reveal>
      </section>

      <section className="mt-12 flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="section-title">Ready to try it?</p>
          <p className="mt-2 text-sm text-muted">Start with the pre-filled example room and inspect every number.</p>
        </div>
        <ButtonLink href="/#get-started" trailing="arrowRight">Open the workspace</ButtonLink>
      </section>

      <p className="mt-8 text-[11px] leading-relaxed text-muted">
        Full implementation notes live in <code className="rounded bg-white px-1.5 py-0.5 font-mono text-[10px] text-ink">backend/docs/method.md</code> and <code className="rounded bg-white px-1.5 py-0.5 font-mono text-[10px] text-ink">docs/production-checklist.md</code> in the repository.
      </p>
    </Shell>
  );
}
