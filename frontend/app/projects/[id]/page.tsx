"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { Shell } from "@/components/Shell";
import { RoomForm } from "@/components/RoomForm";
import { api, errorMessages } from "@/lib/api";
import { fmt, fmtDate } from "@/lib/format";
import type { AssessmentRecord, Project, ReferenceOptions } from "@/lib/types";
import { Icon } from "@/components/Icons";
import { Alert, Badge, Button, ButtonLink, Card, EmptyState, Skeleton } from "@/components/ui";

type ProjectDetail = Project & { assessments: AssessmentRecord[] };

export default function ProjectPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const projectId = params.id;
  const [project, setProject] = useState<ProjectDetail | null>(null);
  const [options, setOptions] = useState<ReferenceOptions | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [deleting, setDeleting] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [detail, reference] = await Promise.all([api.getProject(projectId), api.referenceOptions()]);
      setProject(detail);
      setOptions(reference);
    } catch (reason) {
      setError(errorMessages(reason)[0]);
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    void load();
  }, [load]);

  const removeProject = async () => {
    if (!project) return;
    setDeleting(true);
    setError("");
    try {
      await api.deleteProject(project.id);
      router.push("/");
    } catch (reason) {
      setError(errorMessages(reason)[0]);
      setDeleting(false);
    }
  };

  return (
    <Shell>
      <nav aria-label="Breadcrumb" className="mb-6">
        <ol className="flex flex-wrap items-center gap-2 text-xs font-semibold text-muted">
          <li><Link href="/" className="hover:text-brand-700">Projects</Link></li>
          <li aria-hidden="true"><Icon name="chevron" size={12} /></li>
          <li aria-current="page" className="text-ink">{project?.project_name ?? "Loading project"}</li>
        </ol>
      </nav>

      {error && (
        <div className="mb-5">
          <Alert tone="danger" title="We could not load this project">
            {error}
            <button type="button" onClick={() => void load()} className="ml-2 font-bold underline underline-offset-2">Try again</button>
          </Alert>
        </div>
      )}

      {loading || !project || !options ? (
        <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_320px]">
          <div className="space-y-4">
            <Skeleton className="h-40 rounded-4xl" />
            <Skeleton className="h-96 rounded-4xl" />
          </div>
          <Skeleton className="h-72 rounded-4xl" />
        </div>
      ) : (
        <>
          <section className="mb-6 flex flex-wrap items-end justify-between gap-4">
            <div>
              <p className="section-title">Project workspace</p>
              <h1 className="mt-2 font-display text-4xl tracking-[-0.03em] text-ink sm:text-5xl">
                {project.project_name}
              </h1>
              <div className="mt-3 flex flex-wrap items-center gap-2">
                <Badge tone="brand" icon="building">{project.location}</Badge>
                <Badge tone="neutral">{project.building_type.replaceAll("_", " ")}</Badge>
                <Badge tone="neutral" icon="clock">Created {fmtDate(project.created_at)}</Badge>
              </div>
            </div>
                        <div className="flex flex-wrap items-center gap-2">
              <ButtonLink href="/" variant="secondary" size="sm" icon="grid">
                All projects
              </ButtonLink>
              {!confirmDelete ? (
                <Button variant="ghost" size="sm" icon="trash" onClick={() => setConfirmDelete(true)} disabled={deleting}>
                  Delete project
                </Button>
              ) : (
                <div className="flex flex-wrap items-center gap-2 rounded-2xl bg-danger-50/80 px-3 py-2 ring-1 ring-inset ring-danger-100">
                  <span className="text-xs font-semibold text-danger-700">Delete this project and all its assessments?</span>
                  <Button variant="danger" size="sm" icon="trash" onClick={() => void removeProject()} disabled={deleting}>
                    {deleting ? "Deleting..." : "Confirm delete"}
                  </Button>
                  <Button variant="ghost" size="sm" onClick={() => setConfirmDelete(false)} disabled={deleting}>
                    Cancel
                  </Button>
                </div>
              )}
            </div>
          </section>

          <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1fr)_320px]">
            <RoomForm projectId={project.id} options={options} />

            <aside className="space-y-5 lg:sticky lg:top-28">
              <Card className="p-5">
                <div className="mb-4 flex items-center justify-between gap-2">
                  <div>
                    <h2 className="text-sm font-extrabold text-ink">Assessment history</h2>
                    <p className="text-[11px] text-muted">Saved records in this project.</p>
                  </div>
                  <Badge tone="brand">{project.assessments.length}</Badge>
                </div>

                {project.assessments.length === 0 ? (
                  <EmptyState
                    icon="file"
                    title="No assessments yet"
                    description="Run the room form to create your first saved, traceable result."
                  />
                ) : (
                  <ol className="space-y-2">
                    {project.assessments.map((assessment) => (
                      <li key={assessment.id}>
                        <Link
                          href={`/assessments/${assessment.id}`}
                          className="group flex items-center justify-between gap-3 rounded-2xl bg-canvas/70 p-3 transition-all duration-300 hover:-translate-y-0.5 hover:bg-brand-50/70"
                        >
                          <span className="min-w-0">
                            <span className="block truncate text-xs font-bold text-ink group-hover:text-brand-700">
                              {assessment.room?.room_name ?? "Room assessment"}
                            </span>
                            <span className="mt-0.5 block text-[10px] text-muted">{fmtDate(assessment.created_at)}</span>
                          </span>
                          <span className="text-right">
                            <span className="block text-xs font-extrabold text-brand-700">
                              {fmt(assessment.calculation?.conversions?.total_kw)} kW
                            </span>
                            <Icon name="arrowUpRight" size={13} className="ml-auto mt-1 text-brand-600" />
                          </span>
                        </Link>
                      </li>
                    ))}
                  </ol>
                )}
              </Card>

              <Card className="p-5">
                <span className="flex h-10 w-10 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">
                  <Icon name="shield" size={18} />
                </span>
                <h2 className="mt-4 text-sm font-extrabold text-ink">Before you run</h2>
                <ul className="mt-3 space-y-2 text-[11px] leading-relaxed text-muted">
                  <li>Values are checked before calculation. Nothing is silently invented.</li>
                  <li>Each input carries a source label visible in the saved report.</li>
                  <li>AI explains the saved numbers; it never changes them.</li>
                  <li>Results are preliminary and require engineering sign-off.</li>
                </ul>
              </Card>
            </aside>
          </div>
        </>
      )}
    </Shell>
  );
}
