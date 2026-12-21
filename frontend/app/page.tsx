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
  { label: "Roof", value: 2364, pct: 74, color: "#2563EB" },
  { label: "Walls", value: 1558, pct: 49, color: "#3B82F6" },
  { label: "Windows", value: 1790, pct: 56, color: "#F59E0B" },
  { label: "People", value: 1210, pct: 38, color: "#06B6D4" },
  { label: "Lighting", value: 720, pct: 23, color: "#14B8A6" },
  { label: "Equipment", value: 978, pct: 31, color: "#6366F1" },
];

export default function HomePage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [options, setOptions] = useState<ReferenceOptions | null>(null);
  const [aiStatus, setAiStatus] = useState<{ available: boolean; reason?: string } | null>(null);
  const [user, setUser] = useState<AuthUser | null>(null);
  const [config, setConfig] = useState<{ allow_signup: boolean } | null>(null);
  const [authMode, setAuthMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [name, setName] = useState("");
  const [buildingType, setBuildingType] = useState("residential");
  const [location, setLocation] = useState("Karachi");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [authBusy, setAuthBusy] = useState(false);

  const loadProjects = async () => {
    const response = await api.listProjects();
    setProjects(response.items);
  };

  useEffect(() => {
    Promise.all([api.referenceOptions(), api.aiStatus(), api.publicConfig()])
      .then(async ([reference, ai, cfg]) => {
        setOptions(reference);
        setAiStatus(ai);
        setConfig({ allow_signup: cfg.allow_signup });
        try {
          const me = await api.me();
          setUser(me);
          await loadProjects();
        } catch {
          setUser(null);
          setProjects([]);
        }
      })
      .catch((reason) => setError(errorMessages(reason)[0]))
      .finally(() => setLoading(false));
  }, []);

  const authenticate = async () => {
    setAuthBusy(true);
    setError("");
    try {
      const result =
        authMode === "register"
          ? await api.register({ name: displayName.trim(), email: email.trim(), password })
          : await api.login({ email: email.trim(), password });
      // The API client needs the Bearer token immediately; otherwise the
      // first request after login relies only on cookies and can return 401.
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
    if (!name.trim()) {
      setError("Enter a project name first.");
      return;
    }
    setCreating(true);
    setError("");
    try {
      const project = await api.createProject({
        project_name: name.trim(),
        building_type: buildingType,
        location: location.trim() || "Karachi",
      });
      setProjects((current) => [project, ...current]);
      setName("");
    } catch (reason) {
      if (reason instanceof ApiError && reason.status === 401) {
        setUser(null);
        setError("Please sign in to create and save projects.");
      } else {
        setError(errorMessages(reason)[0]);
      }
    } finally {
      setCreating(false);
    }
  };

  return (
    <Shell user={user} onSignOut={signOut}>
      <section className="relative overflow-hidden rounded-5xl bg-ink px-6 py-10 text-white shadow-float sm:px-10 sm:py-14">
        <div className="pointer-events-none absolute inset-0" aria-hidden="true">
          <div className="absolute -left-24 -top-32 h-96 w-96 rounded-full bg-brand-500/25 blur-3xl" />
          <div className="absolute -right-20 top-10 h-96 w-96 rounded-full bg-cyan-500/20 blur-3xl" />
          <div className="absolute bottom-0 right-1/3 h-64 w-64 rounded-full bg-accent-500/10 blur-3xl" />
          <div className="absolute inset-0 opacity-[0.06] [background-image:linear-gradient(rgba(255,255,255,.4)_1px,transparent_1px),linear-gradient(90deg,rgba(255,255,255,.4)_1px,transparent_1px)] [background-size:48px_48px]" />
        </div>

        <div className="relative grid items-center gap-10 lg:grid-cols-[1.05fr_0.95fr]">
          <Reveal>
            <Eyebrow><span className="text-cyan-300">Preliminary cooling-load intelligence</span></Eyebrow>
            <h1 className="mt-6 text-4xl font-extrabold leading-[1.05] tracking-[-0.055em] sm:text-5xl lg:text-[3.6rem]">
              Know the load <span className="text-cyan-300">before</span> you choose the AC.
            </h1>
            <p className="mt-5 max-w-xl text-sm leading-relaxed text-white/70 sm:text-base">
              One room in. A traceable sensible and latent load breakdown out. Every number comes from a
              deterministic engine; AI only explains the result that was already saved.
            </p>

            <div className="mt-8 flex flex-wrap gap-3">
              <ButtonLink href="#get-started" trailing="arrowRight">
                Start an assessment
              </ButtonLink>
              <Link
                href="/method"
                className="inline-flex items-center gap-2 rounded-full px-5 py-3 text-sm font-bold text-white/80 ring-1 ring-inset ring-white/20 transition-all duration-500 ease-fluid hover:-translate-y-0.5 hover:bg-white/10 hover:text-white"
              >
                <Icon name="layers" size={16} />
                See the method
              </Link>
            </div>

            <div className="mt-9 flex flex-wrap gap-2">
              {[
                { icon: "check" as const, label: "Deterministic numbers" },
                { icon: "shield" as const, label: "Grounded explanations" },
                { icon: "grid" as const, label: "SI units by default" },
              ].map((item) => (
                <span key={item.label} className="inline-flex items-center gap-2 rounded-full bg-white/[0.06] px-3 py-1.5 text-[11px] font-bold text-white/80 ring-1 ring-inset ring-white/10">
                  <Icon name={item.icon} size={13} className="text-cyan-300" />
                  {item.label}
                </span>
              ))}
            </div>
          </Reveal>

          <Reveal delay={120}>
            <div className="relative rounded-4xl bg-white/[0.06] p-2 ring-1 ring-inset ring-white/15 backdrop-blur-xl">
              <div className="relative overflow-hidden rounded-[calc(2rem-0.5rem)] bg-white p-5 text-ink shadow-lift sm:p-6">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <p className="text-[10px] font-extrabold uppercase tracking-[0.2em] text-brand-700">Example report</p>
                    <h2 className="mt-1 text-lg font-extrabold tracking-[-0.03em]">Karachi demonstration room</h2>
                    <p className="mt-1 text-[11px] text-muted">6 × 4 × 3 m · 3 occupants · 4 m² glazing</p>
                  </div>
                  <Badge tone="brand" icon="check">Saved result</Badge>
                </div>

                <div className="mt-5 grid grid-cols-3 gap-2">
                  {[
                    { label: "Total load", value: "8.62", unit: "kW" },
                    { label: "In tons", value: "2.45", unit: "TR" },
                    { label: "Selected", value: "3.0", unit: "TR" },
                  ].map((stat) => (
                    <div key={stat.label} className="tile">
                      <p className="text-[9px] font-bold uppercase tracking-[0.14em] text-muted">{stat.label}</p>
                      <p className="mt-1 text-xl font-extrabold tracking-[-0.04em] text-ink sm:text-2xl">
                        {stat.value}<span className="ml-1 text-[10px] font-bold text-muted">{stat.unit}</span>
                      </p>
                    </div>
                  ))}
                </div>

                <div className="mt-5 space-y-2.5">
                  {SAMPLE_BREAKDOWN.map((item) => (
                    <div key={item.label} className="flex items-center gap-3">
                      <span className="w-20 shrink-0 text-[11px] font-semibold text-ink-soft">{item.label}</span>
                      <span className="h-2 flex-1 overflow-hidden rounded-full bg-canvas">
                        <span
                          className="block h-full rounded-full"
                          style={{ width: `${item.pct}%`, backgroundColor: item.color }}
                        />
                      </span>
                      <span className="w-14 text-right font-mono text-[10px] text-muted">{item.value} W</span>
                    </div>
                  ))}
                </div>

                <div className="mt-5 flex items-center justify-between border-t border-line pt-4">
                  <span className="text-[10px] leading-relaxed text-muted">
                    Illustrative output only. Run your own room for saved numbers.
                  </span>
                  <span className="inline-flex items-center gap-1 text-[10px] font-bold text-brand-700">
                    PDF ready <Icon name="download" size={12} />
                  </span>
                </div>
              </div>
            </div>
          </Reveal>
        </div>
      </section>

      <section className="mt-16">
        <Reveal>
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div className="max-w-2xl">
              <p className="section-title">Why teams trust the output</p>
              <h2 className="mt-2 text-3xl font-extrabold tracking-[-0.04em] text-ink sm:text-4xl">
                Built for decisions you can defend.
              </h2>
            </div>
            <Badge tone="neutral" icon="clock">Preliminary by design</Badge>
          </div>
        </Reveal>

        <div className="mt-8 grid gap-4 md:grid-cols-3">
          {[
            {
              icon: "gauge" as const,
              title: "A deterministic core",
              body: "Heat-balance calculations run before any model is called. The saved record is the single source of truth for every number in the report, chart, PDF and chat.",
              tone: "bg-brand-50 text-brand-600",
            },
            {
              icon: "spark" as const,
              title: "Grounded, not generative",
              body: "Explanations may only use values from the saved assessment. Unsupported numbers are blocked, and deterministic text takes over when AI is unavailable.",
              tone: "bg-cyan-500/10 text-cyan-600",
            },
            {
              icon: "shield" as const,
              title: "Traceable by default",
              body: "Each input carries one source label. Omissions are reported, assumptions stay visible, and method IDs travel with every contributor.",
              tone: "bg-accent-50 text-accent-600",
            },
          ].map((item, index) => (
            <Reveal key={item.title} delay={index * 80}>
              <Card className="h-full">
                <span className={`flex h-11 w-11 items-center justify-center rounded-2xl ${item.tone}`}>
                  <Icon name={item.icon} size={20} />
                </span>
                <h3 className="mt-5 text-lg font-extrabold tracking-[-0.025em] text-ink">{item.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-muted">{item.body}</p>
              </Card>
            </Reveal>
          ))}
        </div>
      </section>

      <section className="mt-16">
        <Reveal>
          <Card tone="dark" className="p-8 sm:p-10">
            <div className="relative z-10 grid gap-8 lg:grid-cols-[0.8fr_1.2fr]">
              <div>
                <p className="text-[10px] font-extrabold uppercase tracking-[0.2em] text-cyan-300">The workflow</p>
                <h2 className="mt-3 text-3xl font-extrabold tracking-[-0.04em]">From input to defensible report.</h2>
                <p className="mt-3 text-sm leading-relaxed text-white/65">
                  No area-only sizing. No silent defaults. No numbers invented by a language model.
                </p>
                <ButtonLink href="/method" variant="secondary" size="sm" icon="arrowUpRight" className="mt-6">
                  Read the method
                </ButtonLink>
              </div>
              <ol className="grid gap-3 sm:grid-cols-2">
                {[
                  { n: "01", title: "Define the room", text: "Geometry, envelope, internal gains and labelled design conditions." },
                  { n: "02", title: "Validate inputs", text: "Required fields and ranges are checked before any calculation runs." },
                  { n: "03", title: "Save the result", text: "Sensible and latent loads, conversions, capacity range and method IDs." },
                  { n: "04", title: "Explain & export", text: "Grounded Q&A, ranked measures and a seven-section PDF from one record." },
                ].map((step) => (
                  <li key={step.n} className="rounded-2xl bg-white/[0.06] p-4 ring-1 ring-inset ring-white/10">
                    <span className="font-mono text-[11px] font-bold text-cyan-300">{step.n}</span>
                    <p className="mt-2 text-sm font-bold">{step.title}</p>
                    <p className="mt-1 text-[11px] leading-relaxed text-white/60">{step.text}</p>
                  </li>
                ))}
              </ol>
            </div>
          </Card>
        </Reveal>
      </section>

      <section id="get-started" className="mt-16 scroll-mt-28">
        <Reveal>
          <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
            <div>
              <p className="section-title">Your workspace</p>
              <h2 className="mt-2 text-3xl font-extrabold tracking-[-0.04em] text-ink sm:text-4xl">
                {user ? "Welcome back." : "Create your first project."}
              </h2>
              <p className="mt-2 max-w-xl text-sm leading-relaxed text-muted">
                Projects are private to your account. Each one keeps its saved assessments, sources and reports together.
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <Badge tone={aiStatus?.available ? "success" : "warning"} icon={aiStatus?.available ? "spark" : "shield"}>
                {aiStatus?.available ? "AI explanations on" : "Deterministic fallback"}
              </Badge>
              <Badge tone="brand" icon="wind">SI units</Badge>
            </div>
          </div>
        </Reveal>

        {error && <div className="mb-5"><Alert tone="danger" title="Something needs attention" role="alert">{error}</Alert></div>}

        {!user ? (
          <div className="grid items-stretch gap-5 lg:grid-cols-[0.9fr_1.1fr]">
            <Card className="p-6 sm:p-8">
              <h3 className="text-xl font-extrabold tracking-[-0.03em] text-ink">
                {authMode === "login" ? "Sign in to HVACision" : "Create your account"}
              </h3>
              <p className="mt-2 text-xs leading-relaxed text-muted">
                Your projects stay private, with a saved audit trail for every action.
              </p>

              <form
                className="mt-6 space-y-4"
                onSubmit={(event) => {
                  event.preventDefault();
                  void authenticate();
                }}
              >
                {authMode === "register" && (
                  <div>
                    <label className="label" htmlFor="auth-name">Full name</label>
                    <input id="auth-name" className="input" autoComplete="name" value={displayName} onChange={(event) => setDisplayName(event.target.value)} required />
                  </div>
                )}
                <div>
                  <label className="label" htmlFor="auth-email">Email address</label>
                  <input id="auth-email" className="input" type="email" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} required />
                </div>
                <div>
                  <label className="label" htmlFor="auth-password">Password</label>
                  <input id="auth-password" className="input" type="password" autoComplete={authMode === "login" ? "current-password" : "new-password"} value={password} onChange={(event) => setPassword(event.target.value)} required minLength={authMode === "register" ? 10 : undefined} />
                  {authMode === "register" && <p className="mt-2 text-[11px] text-muted">At least 10 characters.</p>}
                </div>
                <Button type="submit" className="w-full" icon={authMode === "login" ? "lock" : "plus"} disabled={authBusy}>
                  {authBusy ? <Spinner className="text-white" /> : null}
                  {authBusy ? "Please wait…" : authMode === "login" ? "Sign in" : "Create account"}
                </Button>
              </form>

              {config?.allow_signup && (
                <button
                  type="button"
                  className="mt-5 w-full text-center text-xs font-bold text-brand-700 hover:underline"
                  onClick={() => {
                    setAuthMode(authMode === "login" ? "register" : "login");
                    setError("");
                  }}
                >
                  {authMode === "login" ? "Need an account? Register" : "Already have an account? Sign in"}
                </button>
              )}
            </Card>

            <Card tone="dark" className="p-7 sm:p-9">
              <div className="relative z-10 flex h-full flex-col justify-between gap-10">
                <div>
                  <p className="text-[10px] font-extrabold uppercase tracking-[0.2em] text-cyan-300">What you get</p>
                  <h3 className="mt-3 max-w-md text-2xl font-extrabold tracking-[-0.04em] sm:text-3xl">
                    A report that shows its work.
                  </h3>
                </div>
                <ul className="space-y-4">
                  {[
                    "A component-by-component load breakdown with method IDs",
                    "Capacity guidance tied to the calculated load",
                    "Grounded explanations you can question",
                    "A PDF and JSON export from the same saved record",
                  ].map((item) => (
                    <li key={item} className="flex items-start gap-3 text-sm text-white/80">
                      <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-cyan-300/15 text-cyan-300">
                        <Icon name="check" size={13} />
                      </span>
                      {item}
                    </li>
                  ))}
                </ul>
                <p className="text-[11px] leading-relaxed text-white/50">
                  Preliminary decision support only. Mechanical engineer sign-off is required before design use.
                </p>
              </div>
            </Card>
          </div>
        ) : (
          <div className="grid gap-5 lg:grid-cols-[360px_1fr]">
            <Card className="h-fit p-6">
              <div className="mb-5 flex items-center gap-3">
                <span className="flex h-10 w-10 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">
                  <Icon name="plus" size={19} />
                </span>
                <div>
                  <h3 className="text-base font-extrabold text-ink">New project</h3>
                  <p className="text-[11px] text-muted">Start a fresh assessment set.</p>
                </div>
              </div>
              <form
                className="space-y-4"
                onSubmit={(event) => {
                  event.preventDefault();
                  void createProject();
                }}
              >
                <div>
                  <label className="label" htmlFor="project-name">Project name *</label>
                  <input id="project-name" className="input" value={name} onChange={(event) => setName(event.target.value)} placeholder="e.g. Karachi demonstration" required />
                </div>
                <div>
                  <label className="label" htmlFor="building-type">Building type</label>
                  <select id="building-type" className="input" value={buildingType} onChange={(event) => setBuildingType(event.target.value)}>
                    {(options?.building_types ?? [{ value: "residential", label: "Residential" }]).map((item) => (
                      <option key={item.value} value={item.value}>{item.label}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="label" htmlFor="location">City / location</label>
                  <input id="location" className="input" value={location} onChange={(event) => setLocation(event.target.value)} />
                </div>
                <Button type="submit" className="w-full" icon={creating ? undefined : "plus"} disabled={creating}>
                  {creating ? <Spinner className="text-white" /> : null}
                  {creating ? "Creating…" : "Create project"}
                </Button>
              </form>
              <p className="mt-4 text-[11px] leading-relaxed text-muted">
                Numbers are deterministic. AI only explains the saved result.
              </p>
            </Card>

            <Card className="p-6">
              <div className="mb-5 flex items-center justify-between gap-3">
                <div>
                  <h3 className="text-base font-extrabold text-ink">Your projects</h3>
                  <p className="text-[11px] text-muted">Open a project to run or revisit assessments.</p>
                </div>
                <Badge tone="neutral">{projects.length} saved</Badge>
              </div>

              {loading ? (
                <div className="grid gap-3 sm:grid-cols-2">
                  {[0, 1, 2, 3].map((item) => <Skeleton key={item} className="h-28" />)}
                </div>
              ) : projects.length === 0 ? (
                <EmptyState
                  icon="building"
                  title="No projects yet"
                  description="Create a project, add a room, then run your first assessment."
                />
              ) : (
                <div className="grid gap-3 sm:grid-cols-2">
                  {projects.map((project) => (
                    <Link
                      key={project.id}
                      href={`/projects/${project.id}`}
                      className="group rounded-2xl bg-canvas/70 p-4 ring-1 ring-inset ring-ink/[0.05] transition-all duration-500 ease-fluid hover:-translate-y-1 hover:bg-brand-50/70 hover:shadow-soft"
                    >
                      <div className="flex items-start justify-between gap-3">
                        <h4 className="text-sm font-extrabold tracking-[-0.01em] text-ink transition-colors group-hover:text-brand-700">
                          {project.project_name}
                        </h4>
                        <Badge tone="brand">{project.assessment_count ?? 0} runs</Badge>
                      </div>
                      <p className="mt-2 text-xs capitalize text-muted">
                        {project.location} · {project.building_type.replaceAll("_", " ")}
                      </p>
                      <div className="mt-4 flex items-center justify-between">
                        <span className="text-[10px] text-muted">Created {fmtDate(project.created_at)}</span>
                        <Icon name="arrowUpRight" size={15} className="text-brand-600 transition-transform duration-500 ease-spring group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
                      </div>
                    </Link>
                  ))}
                </div>
              )}
            </Card>
          </div>
        )}
      </section>
    </Shell>
  );
}
