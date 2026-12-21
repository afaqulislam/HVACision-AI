"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Shell } from "@/components/Shell";
import { api, ApiError, errorMessages, setAccessToken, type AuthUser } from "@/lib/api";
import { fmtDate } from "@/lib/format";
import type { Project, ReferenceOptions } from "@/lib/types";
import { Icon } from "@/components/Icons";
import {
  Alert, Badge, Button, ButtonLink, Card, EmptyState, Eyebrow, Reveal, Skeleton, Spinner,
} from "@/components/ui";

const SAMPLE_BREAKDOWN = [
  { label: "Roof", value: 2364, pct: 74, color: "#1F5C4E" },
  { label: "Walls", value: 1558, pct: 49, color: "#6A9E8E" },
  { label: "Windows", value: 1790, pct: 56, color: "#C47A2C" },
  { label: "People", value: 1210, pct: 38, color: "#8B9A92" },
  { label: "Lighting", value: 720, pct: 23, color: "#D8CDBF" },
  { label: "Equipment", value: 978, pct: 31, color: "#3F474A" },
];

export default function HomePage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [options, setOptions] = useState<ReferenceOptions | null>(null);
  const [aiStatus, setAiStatus] = useState<{ available: boolean; reason?: string } | null>(null);
  const [user, setUser] = useState<AuthUser | null>(null);
  const [authMode, setAuthMode] = useState<"login" | "register">("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [authBusy, setAuthBusy] = useState(false);
  const [showCreate, setShowCreate] = useState(false);
  const [projectName, setProjectName] = useState("");
  const [buildingType, setBuildingType] = useState("residential");
  const [location, setLocation] = useState("Karachi");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadProjects = async () => {
    const response = await api.listProjects();
    setProjects(response.items);
  };

  useEffect(() => {
    (async () => {
      try {
        const [reference, ai] = await Promise.all([api.referenceOptions(), api.aiStatus()]);
        setOptions(reference);
        setAiStatus(ai);
        try {
          const me = await api.me();
          setUser(me);
          await loadProjects();
        } catch (reason) {
          if (!(reason instanceof ApiError) || reason.status !== 401) {
            setError(errorMessages(reason)[0]);
          }
        }
      } catch (reason) {
        setError(errorMessages(reason)[0]);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const submitAuth = async () => {
    setAuthBusy(true);
    setError("");
    try {
      const result =
        authMode === "register"
          ? await api.register({ name: name.trim(), email: email.trim(), password })
          : await api.login({ email: email.trim(), password });
      setAccessToken(result.access_token);
      setUser(result.user);
      setPassword("");
      await loadProjects();
    } catch (reason) {
      setError(errorMessages(reason)[0]);
    } finally {
      setAuthBusy(false);
    }
  };

  const signOut = async () => {
    await api.logout().catch(() => undefined);
    setAccessToken(null);
    setUser(null);
    setProjects([]);
  };

  const createProject = async () => {
    if (!user) {
      setError("Please sign in to create and save projects.");
      return;
    }
    if (!projectName.trim()) return;
    try {
      await api.createProject({ project_name: projectName.trim(), building_type: buildingType, location: location.trim() });
      setProjectName("");
      setShowCreate(false);
      await loadProjects();
    } catch (reason) {
      setError(errorMessages(reason)[0]);
    }
  };

  return (
    <Shell user={user} onSignOut={signOut}>
      {/* ── Hero ─────────────────────────────────────────────── */}
      <section className="grid items-end gap-10 pb-8 pt-4 lg:grid-cols-[1.05fr_0.95fr] lg:gap-14 lg:pb-16">
        <Reveal className="max-w-3xl">
          <Eyebrow>Preliminary HVAC decision support</Eyebrow>
          <h1 className="mt-7 font-display text-5xl leading-[0.95] tracking-[-0.04em] text-ink sm:text-6xl lg:text-7xl">
            Cooling loads,
            <span className="block italic text-brand-700">made legible.</span>
          </h1>
          <p className="mt-7 max-w-xl text-base leading-relaxed text-muted sm:text-lg">
            HVACision calculates a room&apos;s sensible, latent, and total cooling load with traceable inputs.
            AI explains the saved result — it never touches the numbers.
          </p>
          <div className="mt-9 flex flex-wrap items-center gap-3">
            <Button
              size="lg"
              icon="arrowRight"
              onClick={() => {
                const target = document.getElementById("workspace");
                target?.scrollIntoView({ behavior: "smooth", block: "start" });
                if (user) setShowCreate(true);
              }}
            >
              {user ? "Create a project" : "Sign in to begin"}
            </Button>
            <ButtonLink href="/method" variant="secondary" size="lg" icon="info">
              Method &amp; limits
            </ButtonLink>
          </div>
          <div className="mt-10 flex flex-wrap gap-x-6 gap-y-3 text-[11px] font-semibold uppercase tracking-[0.14em] text-muted">
            <span className="flex items-center gap-2"><Icon name="check" size={14} className="text-brand-600" /> SI units</span>
            <span className="flex items-center gap-2"><Icon name="check" size={14} className="text-brand-600" /> Source-labelled inputs</span>
            <span className="flex items-center gap-2"><Icon name="check" size={14} className="text-brand-600" /> Grounded AI</span>
          </div>
        </Reveal>

        <Reveal delay={120} className="lg:pb-2">
          <div className="bezel">
            <div className="card relative overflow-hidden p-6 sm:p-8">
              <div className="flex items-start justify-between gap-4">
                <div>
                  <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-muted">Sample assessment</p>
                  <p className="mt-2 text-sm font-semibold text-ink-soft">South-facing office · Karachi</p>
                </div>
                <Badge tone="accent" icon="clock">Preliminary</Badge>
              </div>

              <div className="mt-8 grid grid-cols-2 gap-6 sm:grid-cols-4">
                <div className="col-span-2 sm:col-span-2">
                  <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-muted">Total cooling load</p>
                  <div className="mt-2 flex items-baseline gap-2">
                    <span className="font-display text-5xl tracking-[-0.04em] text-ink">8.62</span>
                    <span className="text-sm font-bold text-muted">kW</span>
                  </div>
                  <p className="mt-2 text-xs text-muted">24,528 BTU/h · 2.45 TR</p>
                </div>
                <div>
                  <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-muted">Sensible</p>
                  <p className="mt-2 text-2xl font-semibold tracking-[-0.03em] text-ink">7.37 <span className="text-xs text-muted">kW</span></p>
                </div>
                <div>
                  <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-muted">Latent</p>
                  <p className="mt-2 text-2xl font-semibold tracking-[-0.03em] text-ink">1.25 <span className="text-xs text-muted">kW</span></p>
                </div>
              </div>

              <div className="mt-8 space-y-3">
                {SAMPLE_BREAKDOWN.map((item) => (
                  <div key={item.label} className="grid grid-cols-[72px_1fr_52px] items-center gap-3">
                    <span className="text-[11px] font-medium text-muted">{item.label}</span>
                    <div className="h-2 rounded-full bg-ink/[0.05]">
                      <div className="h-2 rounded-full transition-all duration-700 ease-fluid" style={{ width: `${item.pct}%`, backgroundColor: item.color }} />
                    </div>
                    <span className="text-right text-[11px] font-semibold tabular-nums text-ink-soft">{item.value.toLocaleString()} W</span>
                  </div>
                ))}
              </div>

              <div className="mt-7 flex items-center justify-between border-t border-line pt-5 text-[11px] text-muted">
                <span className="flex items-center gap-2"><span className="h-1.5 w-1.5 rounded-full bg-brand-600" /> Calculated, not estimated</span>
                <span>PDF ready</span>
              </div>
            </div>
          </div>
        </Reveal>
      </section>

      {/* ── Trust strip ──────────────────────────────────────── */}
      <Reveal className="border-y border-line/80 py-6">
        <div className="grid gap-4 text-sm text-ink-soft sm:grid-cols-3">
          <div className="flex items-start gap-3">
            <span className="mt-0.5 flex h-8 w-8 items-center justify-center rounded-full bg-white ring-1 ring-inset ring-ink/[0.06]"><Icon name="layers" size={15} className="text-brand-700" /></span>
            <p><span className="font-semibold text-ink">Traceable inputs.</span> Every value carries a source label.</p>
          </div>
          <div className="flex items-start gap-3">
            <span className="mt-0.5 flex h-8 w-8 items-center justify-center rounded-full bg-white ring-1 ring-inset ring-ink/[0.06]"><Icon name="shield" size={15} className="text-brand-700" /></span>
            <p><span className="font-semibold text-ink">Deterministic engine.</span> Same inputs, same numbers.</p>
          </div>
          <div className="flex items-start gap-3">
            <span className="mt-0.5 flex h-8 w-8 items-center justify-center rounded-full bg-white ring-1 ring-inset ring-ink/[0.06]"><Icon name="spark" size={15} className="text-brand-700" /></span>
            <p><span className="font-semibold text-ink">Grounded AI.</span> Explanations stay inside the saved record.</p>
          </div>
        </div>
      </Reveal>

      {/* ── How it works ─────────────────────────────────────── */}
      <section className="py-20 sm:py-28">
        <Reveal>
          <p className="section-title">How it works</p>
          <h2 className="mt-4 max-w-2xl font-display text-4xl tracking-[-0.03em] text-ink sm:text-5xl">
            From room data to a defensible estimate.
          </h2>
        </Reveal>
        <div className="mt-12 grid gap-5 md:grid-cols-3">
          {[
            { n: "01", icon: "building" as const, title: "Define the room", text: "Enter geometry, envelope, occupancy and design conditions in SI units. Each input is labelled by source." },
            { n: "02", icon: "chart" as const, title: "Run the calculation", text: "A transparent heat-balance engine computes sensible, latent and total load — then sizes capacity." },
            { n: "03", icon: "file" as const, title: "Review and export", text: "Read grounded explanations, ask questions, and export a PDF/JSON record for your project file." },
          ].map((step, i) => (
            <Reveal key={step.n} delay={i * 100}>
              <div className="bezel h-full">
                <div className="card h-full">
                  <div className="flex items-center justify-between">
                    <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-brand-50 text-brand-700 ring-1 ring-inset ring-brand-600/10">
                      <Icon name={step.icon} size={20} />
                    </span>
                    <span className="font-display text-2xl text-ink/15">{step.n}</span>
                  </div>
                  <h3 className="mt-8 text-lg font-extrabold tracking-[-0.02em] text-ink">{step.title}</h3>
                  <p className="mt-3 text-sm leading-relaxed text-muted">{step.text}</p>
                </div>
              </div>
            </Reveal>
          ))}
        </div>
      </section>

      {/* ── Workspace ────────────────────────────────────────── */}
      <section id="workspace" className="scroll-mt-28 pb-10">
        <Reveal>
          <div className="flex flex-col gap-5 border-t border-line/80 pt-16 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <p className="section-title">Workspace</p>
              <h2 className="mt-4 font-display text-4xl tracking-[-0.03em] text-ink sm:text-5xl">
                {user ? "Your projects." : "Start with a project."}
              </h2>
              <p className="mt-3 max-w-lg text-sm leading-relaxed text-muted">
                {user ? `Signed in as ${user.email}.` : "Sign in to save projects, run assessments, and export reports."}
              </p>
            </div>
            {user && (
              <Button icon={showCreate ? "close" : "plus"} variant={showCreate ? "secondary" : "primary"} onClick={() => setShowCreate((v) => !v)}>
                {showCreate ? "Cancel" : "New project"}
              </Button>
            )}
          </div>
        </Reveal>

        {error && <div className="mt-6"><Alert tone="danger" title="Something needs attention">{error}</Alert></div>}

        {!user ? (
          <Reveal className="mt-8">
            <div className="bezel max-w-xl">
              <Card className="p-7 sm:p-8">
                <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-muted">{authMode === "login" ? "Welcome back" : "Create account"}</p>
                <h3 className="mt-3 font-display text-3xl tracking-[-0.02em] text-ink">
                  {authMode === "login" ? "Sign in to HVACision" : "Create your account"}
                </h3>
                <div className="mt-7 space-y-4">
                  {authMode === "register" && (
                    <div>
                      <label htmlFor="name" className="label">Full name</label>
                      <input id="name" className="input" value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" />
                    </div>
                  )}
                  <div>
                    <label htmlFor="email" className="label">Email</label>
                    <input id="email" type="email" className="input" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" />
                  </div>
                  <div>
                    <label htmlFor="password" className="label">Password</label>
                    <input id="password" type="password" className="input" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete={authMode === "login" ? "current-password" : "new-password"} />
                    {authMode === "register" && <p className="mt-2 text-[11px] text-muted">Minimum 10 characters.</p>}
                  </div>
                  <Button className="w-full" onClick={submitAuth} disabled={authBusy} icon={authBusy ? undefined : "arrowRight"}>
                    {authBusy ? <Spinner className="text-white" /> : null}
                    {authBusy ? "Please wait…" : authMode === "login" ? "Sign in" : "Create account"}
                  </Button>
                  <button
                    type="button"
                    className="w-full text-center text-sm font-semibold text-muted transition-colors hover:text-ink"
                    onClick={() => { setAuthMode(authMode === "login" ? "register" : "login"); setError(""); }}
                  >
                    {authMode === "login" ? "Need an account? Register" : "Already have an account? Sign in"}
                  </button>
                </div>
              </Card>
            </div>
          </Reveal>
        ) : (
          <>
            {showCreate && (
              <Reveal className="mt-8">
                <div className="bezel max-w-3xl">
                  <Card className="p-7">
                    <h3 className="text-lg font-extrabold tracking-[-0.02em] text-ink">New project</h3>
                    <p className="mt-1 text-sm text-muted">A project groups room assessments for one building.</p>
                    <div className="mt-6 grid gap-4 sm:grid-cols-3">
                      <div className="sm:col-span-3">
                        <label htmlFor="project_name" className="label">Project name</label>
                        <input id="project_name" className="input" placeholder="e.g. Clifton Office – 2nd Floor" value={projectName} onChange={(e) => setProjectName(e.target.value)} />
                      </div>
                      <div>
                        <label htmlFor="building_type" className="label">Building type</label>
                        <select id="building_type" className="input" value={buildingType} onChange={(e) => setBuildingType(e.target.value)}>
                          {(options?.building_types ?? [{ value: "residential", label: "Residential" }]).map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
                        </select>
                      </div>
                      <div className="sm:col-span-2">
                        <label htmlFor="location" className="label">Location</label>
                        <input id="location" className="input" value={location} onChange={(e) => setLocation(e.target.value)} />
                      </div>
                    </div>
                    <div className="mt-6 flex flex-wrap gap-3">
                      <Button onClick={createProject} icon="check">Create project</Button>
                      <Button variant="ghost" onClick={() => setShowCreate(false)}>Cancel</Button>
                    </div>
                  </Card>
                </div>
              </Reveal>
            )}

            <div className="mt-8">
              {loading ? (
                <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-44 rounded-4xl" />)}</div>
              ) : projects.length === 0 ? (
                <EmptyState icon="building" title="No projects yet" description="Create a project to run your first traceable cooling-load assessment." action={<Button icon="plus" onClick={() => setShowCreate(true)}>Create a project</Button>} />
              ) : (
                <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
                  {projects.map((project, i) => (
                    <Reveal key={project.id} delay={i * 70}>
                      <Link href={`/projects/${project.id}`} className="bezel group block h-full">
                        <article className="card flex h-full flex-col transition-all duration-500 ease-fluid group-hover:-translate-y-1 group-hover:shadow-float">
                          <div className="flex items-start justify-between gap-4">
                            <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-brand-50 text-brand-700 ring-1 ring-inset ring-brand-600/10">
                              <Icon name="building" size={20} />
                            </span>
                            <Badge tone="neutral">{project.assessment_count ?? 0} saved</Badge>
                          </div>
                          <h3 className="mt-8 text-lg font-extrabold tracking-[-0.02em] text-ink transition-colors group-hover:text-brand-700">{project.project_name}</h3>
                          <p className="mt-1 text-sm text-muted">{project.location} · {project.building_type.replaceAll("_", " ")}</p>
                          <div className="mt-auto flex items-center justify-between gap-3 pt-8 text-[11px] font-medium text-muted">
                            <span>{fmtDate(project.created_at)}</span>
                            <span className="flex items-center gap-1 font-bold text-brand-700">Open <Icon name="arrowRight" size={13} className="transition-transform duration-500 ease-fluid group-hover:translate-x-1" /></span>
                          </div>
                        </article>
                      </Link>
                    </Reveal>
                  ))}
                </div>
              )}
            </div>
          </>
        )}
      </section>

      <Reveal className="mt-10">
        <div className="flex flex-wrap items-center gap-x-5 gap-y-2 rounded-3xl bg-white/60 px-5 py-4 text-[11px] text-muted ring-1 ring-inset ring-ink/[0.05]">
          <span className="font-bold text-ink-soft">System</span>
          <span className="flex items-center gap-2"><span className={aiStatus?.available ? "h-1.5 w-1.5 rounded-full bg-brand-600" : "h-1.5 w-1.5 rounded-full bg-copper-500"} /> AI explanations: {aiStatus?.available ? "available" : "deterministic fallback"}</span>
          <span className="flex items-center gap-2"><span className="h-1.5 w-1.5 rounded-full bg-ink/30" /> Governance: pending engineer sign-off</span>
        </div>
      </Reveal>
    </Shell>
  );
}
