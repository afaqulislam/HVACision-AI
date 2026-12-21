"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { Shell } from "@/components/Shell";
import { LoadBreakdown } from "@/components/LoadBreakdown";
import { CapacityCard } from "@/components/CapacityCard";
import { ExplanationCard } from "@/components/ExplanationCard";
import { EnergyRecommendations } from "@/components/EnergyRecommendations";
import { AssistantChat } from "@/components/AssistantChat";
import { InputsTable } from "@/components/InputsTable";
import { api, errorMessages } from "@/lib/api";
import { fmt, fmtDate } from "@/lib/format";
import type { AssessmentRecord } from "@/lib/types";
import { Icon } from "@/components/Icons";
import { Alert, Badge, Button, Card, Skeleton, Stat } from "@/components/ui";

const ROLE_ORDER = ["thermal", "hvac", "energy", "report"] as const;

export default function AssessmentPage() {
  const params = useParams<{ id: string }>();
  const assessmentId = params.id;
  const [record, setRecord] = useState<AssessmentRecord | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [downloading, setDownloading] = useState<"pdf" | "json" | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      setRecord(await api.getAssessment(assessmentId));
    } catch (reason) {
      setError(errorMessages(reason)[0]);
    } finally {
      setLoading(false);
    }
  }, [assessmentId]);

  useEffect(() => {
    void load();
  }, [load]);

  const refreshExplanations = async () => {
    setRefreshing(true);
    setError("");
    try {
      const response = await api.refreshExplanations(assessmentId);
      const asAny = response as any;
      const pending = asAny?.status === "pending";
      const explanations =
        asAny?.explanations && typeof asAny.explanations === "object"
          ? (asAny.explanations as AssessmentRecord["explanations"])
          : (response as AssessmentRecord["explanations"]);
      setRecord((current) =>
        current ? { ...current, explanations: pending ? current.explanations : explanations } : current,
      );
      if (pending) {
        setError("AI explanations are being generated. Refresh this page in a moment.");
      }
    } catch (reason) {
      setError(errorMessages(reason)[0]);
    } finally {
      setRefreshing(false);
    }
  };

  const downloadReport = async (format: "pdf" | "json") => {
    setDownloading(format);
    setError("");
    try {
      if (format === "pdf") await api.downloadReport(assessmentId);
      else await api.downloadJson(assessmentId);
    } catch (reason) {
      setError(errorMessages(reason)[0]);
    } finally {
      setDownloading(null);
    }
  };

  if (loading || !record) {
    return (
      <Shell>
        <Skeleton className="h-56 rounded-5xl" />
        <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {[0, 1, 2, 3].map((item) => <Skeleton key={item} className="h-24 rounded-4xl" />)}
        </div>
        <div className="mt-6 grid gap-5 lg:grid-cols-2">
          <Skeleton className="h-96 rounded-4xl" />
          <Skeleton className="h-96 rounded-4xl" />
        </div>
      </Shell>
    );
  }

  const conversions = record.calculation.conversions;
  const capacity = record.capacity;
  const breakdown = record.calculation.component_breakdown ?? [];

  return (
    <Shell>
      <nav aria-label="Breadcrumb" className="mb-6">
        <ol className="flex flex-wrap items-center gap-2 text-xs font-semibold text-muted">
          <li><Link href="/" className="hover:text-brand-700">Projects</Link></li>
          <li aria-hidden="true"><Icon name="chevron" size={12} /></li>
          <li><Link href={`/projects/${record.project_id}`} className="hover:text-brand-700">{record.project?.project_name ?? "Project"}</Link></li>
          <li aria-hidden="true"><Icon name="chevron" size={12} /></li>
          <li aria-current="page" className="text-ink">{record.room?.room_name ?? "Assessment"}</li>
        </ol>
      </nav>

      {error && (
        <div className="mb-5">
          <Alert tone="danger" title="Could not complete that action">{error}</Alert>
        </div>
      )}

      <Card tone="dark" className="p-6 sm:p-8">
        <div className="relative z-10">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <p className="text-[10px] font-extrabold uppercase tracking-[0.2em] text-[#D89B63]">Saved assessment report</p>
              <h1 className="mt-3 font-display text-4xl tracking-[-0.04em] sm:text-5xl">
                {record.room?.room_name ?? "Room assessment"}
              </h1>
              <p className="mt-3 text-sm text-white/65">
                {record.project?.project_name ?? "Project"}
                <span className="mx-2 text-white/30">|</span>
                {fmtDate(record.created_at)}
                <span className="mx-2 text-white/30">|</span>
                Method: {record.calculation.method_id}
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <Button
                variant="secondary"
                size="sm"
                icon="download"
                onClick={() => void downloadReport("pdf")}
                disabled={downloading !== null}
              >
                {downloading === "pdf" ? "Preparing PDF..." : "PDF report"}
              </Button>
              <Button
                size="sm"
                icon="download"
                onClick={() => void downloadReport("json")}
                disabled={downloading !== null}
                className="bg-white/10 text-white ring-1 ring-inset ring-white/15 shadow-none hover:bg-white/20 hover:text-white"
              >
                {downloading === "json" ? "Preparing JSON..." : "JSON export"}
              </Button>
              <Button
                size="sm"
                icon="refresh"
                onClick={() => void refreshExplanations()}
                disabled={refreshing}
                className="bg-transparent text-white/75 shadow-none hover:bg-white/10 hover:text-white"
              >
                {refreshing ? "Refreshing..." : "Refresh AI notes"}
              </Button>
            </div>
          </div>

          <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Stat tone="dark" label="Total cooling load" value={fmt(conversions.total_kw)} unit="kW" hint={`${fmt(record.calculation.total_load_w)} W total`} />
            <Stat tone="dark" label="Sensible" value={fmt(conversions.sensible_kw)} unit="kW" hint={`${fmt(record.calculation.sensible_load_w)} W`} />
            <Stat tone="dark" label="Latent" value={fmt(conversions.latent_kw)} unit="kW" hint={`${fmt(record.calculation.latent_load_w)} W`} />
            <Stat tone="dark" label="Equivalent" value={fmt(conversions.total_tr)} unit="TR" hint={`${fmt(conversions.total_btu_h, 0)} BTU/h`} />
          </div>
        </div>
      </Card>

      <section className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: "Floor area", value: fmt(record.calculation.geometry.floor_area_m2), unit: "m²" },
          { label: "Volume", value: fmt(record.calculation.geometry.volume_m3), unit: "m³" },
          { label: "Occupancy", value: fmt(record.room?.occupancy ?? 0, 0), unit: "persons" },
          { label: "Selected capacity", value: fmt(capacity.selected_capacity_tr, 1), unit: "TR" },
        ].map((item) => (
          <Card key={item.label} className="p-5">
            <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-muted">{item.label}</p>
            <p className="mt-2 text-2xl font-extrabold tracking-[-0.04em] text-ink">
              {item.value}<span className="ml-1 text-xs font-bold text-muted">{item.unit}</span>
            </p>
          </Card>
        ))}
      </section>

      <section className="mt-5 grid min-w-0 items-stretch gap-4 lg:grid-cols-2">
        <LoadBreakdown items={breakdown} totalW={record.calculation.total_load_w} />
        <CapacityCard capacity={capacity} />
      </section>

      <section className="mt-10 sm:mt-12">
        <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
          <div>
            <p className="section-title">Agent explanations</p>
            <h2 className="mt-2 font-display text-3xl tracking-[-0.03em] text-ink sm:text-4xl">
              Four lenses on the same saved result.
            </h2>
          </div>
          <Badge tone="neutral" icon="shield">No invented numbers</Badge>
        </div>
        <div className="grid min-w-0 gap-4 sm:grid-cols-2">
          {ROLE_ORDER.map((role) => (
            <ExplanationCard key={role} explanation={record.explanations?.[role]} />
          ))}
        </div>
      </section>

      <section className="mt-10 grid min-w-0 items-stretch gap-4 sm:mt-12 lg:grid-cols-2">
        <EnergyRecommendations items={record.recommendations ?? []} />
        <AssistantChat assessmentId={record.id} />
      </section>

      <section className="mt-10 grid min-w-0 items-start gap-4 sm:mt-12 lg:grid-cols-2">
        <InputsTable snapshot={record.input_snapshot ?? {}} />

        <Card className="p-6">
          <div className="mb-5 flex items-center gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-2xl bg-copper-50 text-copper-600">
              <Icon name="question" size={19} />
            </span>
            <div>
              <h2 className="text-base font-extrabold text-ink">Assumptions &amp; limits</h2>
              <p className="text-[11px] text-muted">Visible so the result can be challenged.</p>
            </div>
          </div>

          <div className="space-y-5 text-xs leading-relaxed text-ink-soft">
            <div>
              <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-brand-700">Assumptions</p>
              <ul className="mt-2 space-y-1.5">
                {(record.calculation.assumptions ?? []).map((item, index) => (
                  <li key={index} className="flex gap-2"><span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-brand-400" />{item}</li>
                ))}
              </ul>
            </div>
            <div>
              <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-brand-700">Omissions</p>
              <ul className="mt-2 space-y-1.5">
                {(record.calculation.omissions ?? []).length === 0 ? (
                  <li className="text-muted">None reported.</li>
                ) : (
                  record.calculation.omissions.map((item, index) => (
                    <li key={index} className="flex gap-2"><span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-copper-400" />{item}</li>
                  ))
                )}
              </ul>
            </div>
            <div>
              <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-brand-700">Method limits</p>
              <ul className="mt-2 space-y-1.5">
                {(record.calculation.method_limits ?? []).map((item, index) => (
                  <li key={index} className="flex gap-2"><span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-danger-600" />{item}</li>
                ))}
              </ul>
            </div>
          </div>
        </Card>
      </section>

      <div className="mt-8 sm:mt-10">
        <Alert tone="warning" title="Preliminary decision support only">
          This report uses documented simplified calculations and demonstration assumptions. It does not
          replace a qualified mechanical engineer, certified HVAC design or a complete professional load
          calculation, and makes no ASHRAE or ACCA compliance claim.
        </Alert>
      </div>
    </Shell>
  );
}
