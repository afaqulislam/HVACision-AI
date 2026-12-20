"use client";

import { useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { api, errorMessages } from "@/lib/api";
import type { ReferenceOptions, Validation } from "@/lib/types";
import { Field } from "./Field";
import { Icon } from "./Icons";
import { Alert, Button, Card, Spinner } from "./ui";

const NUMERIC_FIELDS = [
  "length_m", "width_m", "height_m", "window_area_m2", "occupants",
  "lighting_w", "equipment_w", "indoor_db_c", "indoor_rh_pct", "outdoor_db_c",
  "outdoor_wb_c", "outdoor_rh_pct", "ventilation_lps_per_person", "infiltration_ach",
];

interface Props {
  projectId: string;
  options: ReferenceOptions;
}

export function RoomForm({ projectId, options }: Props) {
  const router = useRouter();
  const design = options.karachi_design_conditions;

  const [values, setValues] = useState<Record<string, string>>({
    room_name: "Living Room",
    floor_level: "Ground",
    length_m: "6",
    width_m: "4",
    height_m: "3",
    wall_type: "brick_plaster_230",
    roof_type: "flat_concrete_dark",
    window_area_m2: "4",
    orientation: "S",
    glazing_type: "single_clear",
    shading_type: "none",
    occupants: "3",
    lighting_w: "120",
    equipment_w: "400",
    indoor_db_c: String(design.indoor_db_c),
    indoor_rh_pct: "50",
    outdoor_db_c: String(design.outdoor_db_c),
    outdoor_wb_c: String(design.outdoor_wb_c),
  });

  const [sources, setSources] = useState<Record<string, string>>({
    indoor_db_c: "assumed",
    outdoor_db_c: "assumed",
    outdoor_wb_c: "assumed",
    indoor_rh_pct: "assumed",
    length_m: "measured",
    width_m: "measured",
    height_m: "measured",
  });

  const [validation, setValidation] = useState<Validation | null>(null);
  const [errors, setErrors] = useState<string[]>([]);
  const [busy, setBusy] = useState<"validate" | "run" | null>(null);

  const area = useMemo(
    () => (Number(values.length_m) || 0) * (Number(values.width_m) || 0),
    [values.length_m, values.width_m],
  );
  const volume = useMemo(() => area * (Number(values.height_m) || 0), [area, values.height_m]);

  const setValue = (name: string, value: string) => {
    setValues((current) => ({ ...current, [name]: value }));
    setValidation(null);
    setErrors([]);
  };
  const setSource = (name: string, value: string) =>
    setSources((current) => ({ ...current, [name]: value }));

  const payload = (): Record<string, unknown> => {
    const body: Record<string, unknown> = {
      project_id: projectId,
      units: "SI",
      sources,
      use_ai: true,
    };
    for (const [key, value] of Object.entries(values)) {
      if (value === "" || value === undefined) continue;
      if (NUMERIC_FIELDS.includes(key)) {
        const number = Number(value);
        body[key] = Number.isNaN(number) ? value : number;
      } else {
        body[key] = value;
      }
    }
    return body;
  };

  const checkInputs = async () => {
    setBusy("validate");
    setErrors([]);
    setValidation(null);
    try {
      const result = await api.validate(payload());
      setValidation(result.validation);
    } catch (error) {
      setErrors(errorMessages(error));
    } finally {
      setBusy(null);
    }
  };

  const runAssessment = async () => {
    setBusy("run");
    setErrors([]);
    setValidation(null);
    try {
      const record = await api.createAssessment(payload());
      router.push(`/assessments/${record.id}`);
    } catch (error) {
      setErrors(errorMessages(error));
      try {
        const result = await api.validate(payload());
        setValidation(result.validation);
      } catch {
        // The original error is already visible; validation is best-effort.
      }
    } finally {
      setBusy(null);
    }
  };

  const applyDemo = () => {
    setValues((current) => ({
      ...current,
      indoor_db_c: String(design.indoor_db_c),
      outdoor_db_c: String(design.outdoor_db_c),
      outdoor_wb_c: String(design.outdoor_wb_c),
    }));
    setSources((current) => ({
      ...current,
      indoor_db_c: "assumed",
      outdoor_db_c: "assumed",
      outdoor_wb_c: "assumed",
    }));
    setValidation(null);
    setErrors([]);
  };

  const field = (
    name: string,
    label: string,
    extra: {
      unit?: string;
      type?: "number" | "text";
      options?: { value: string; label: string }[];
      required?: boolean;
      hint?: string;
    } = {},
  ) => (
    <Field
      key={name}
      name={name}
      label={label}
      value={values[name] ?? ""}
      onChange={setValue}
      source={sources[name] ?? "user-provided"}
      onSourceChange={setSource}
      sourceLabels={options.source_labels}
      {...extra}
    />
  );

  return (
    <div className="space-y-5">
      <Card>
        <div className="mb-5 flex items-start gap-3">
          <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">
            <Icon name="layers" size={19} />
          </span>
          <div>
            <h2 className="text-lg font-extrabold tracking-[-0.02em] text-ink">Room identity</h2>
            <p className="mt-0.5 text-xs text-muted">Name the space you are analysing.</p>
          </div>
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          {field("room_name", "Room name", { type: "text", required: true })}
          {field("floor_level", "Floor level", { type: "text", hint: "optional" })}
        </div>
      </Card>

      <Card>
        <div className="mb-5 flex items-start gap-3">
          <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-cyan-500/10 text-cyan-600">
            <Icon name="grid" size={19} />
          </span>
          <div>
            <h2 className="text-lg font-extrabold tracking-[-0.02em] text-ink">Geometry</h2>
            <p className="mt-0.5 text-xs text-muted">Every derived value stays visible and traceable.</p>
          </div>
        </div>
        <div className="grid gap-4 sm:grid-cols-3">
          {field("length_m", "Length", { unit: "m", required: true })}
          {field("width_m", "Width", { unit: "m", required: true })}
          {field("height_m", "Height", { unit: "m", required: true })}
        </div>
        <div className="mt-5 grid gap-3 sm:grid-cols-2">
          <div className="tile flex items-center justify-between">
            <span className="text-[10px] font-bold uppercase tracking-[0.16em] text-muted">Floor area</span>
            <strong className="text-lg font-extrabold text-ink">{area.toFixed(2)} <span className="text-xs text-muted">m²</span></strong>
          </div>
          <div className="tile flex items-center justify-between">
            <span className="text-[10px] font-bold uppercase tracking-[0.16em] text-muted">Volume</span>
            <strong className="text-lg font-extrabold text-ink">{volume.toFixed(2)} <span className="text-xs text-muted">m³</span></strong>
          </div>
        </div>
      </Card>

      <Card>
        <div className="mb-5 flex items-start gap-3">
          <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-accent-50 text-accent-600">
            <Icon name="shield" size={19} />
          </span>
          <div>
            <h2 className="text-lg font-extrabold tracking-[-0.02em] text-ink">Building envelope</h2>
            <p className="mt-0.5 text-xs text-muted">Materials carry labelled demonstration properties.</p>
          </div>
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          {field("wall_type", "Wall construction", { options: options.wall_types, required: true })}
          {field("roof_type", "Roof construction", { options: options.roof_types, required: true })}
          {field("window_area_m2", "Window area", { unit: "m²", required: true })}
          {field("orientation", "Window orientation", { options: options.orientations, required: true })}
          {field("glazing_type", "Glazing type", { options: options.glazing_types, required: true })}
          {field("shading_type", "Shading type", { options: options.shading_types, required: true })}
        </div>
        <p className="mt-5 rounded-2xl bg-accent-50/70 p-3 text-[11px] leading-relaxed text-accent-600">
          U-values, SHGC and shading factors are demonstration assumptions pending engineering review.
          They are never presented as code-compliant design values.
        </p>
      </Card>

      <Card>
        <div className="mb-5 flex items-start gap-3">
          <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">
            <Icon name="bolt" size={19} />
          </span>
          <div>
            <h2 className="text-lg font-extrabold tracking-[-0.02em] text-ink">Internal gains</h2>
            <p className="mt-0.5 text-xs text-muted">People, lighting and equipment, all in SI units.</p>
          </div>
        </div>
        <div className="grid gap-4 sm:grid-cols-3">
          {field("occupants", "Occupants", { unit: "persons", required: true })}
          {field("lighting_w", "Lighting load", { unit: "W", required: true })}
          {field("equipment_w", "Equipment load", { unit: "W", required: true })}
        </div>
      </Card>

      <Card>
        <div className="mb-5 flex flex-wrap items-start justify-between gap-3">
          <div className="flex items-start gap-3">
            <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-cyan-500/10 text-cyan-600">
              <Icon name="thermometer" size={19} />
            </span>
            <div>
              <h2 className="text-lg font-extrabold tracking-[-0.02em] text-ink">Design conditions</h2>
              <p className="mt-0.5 text-xs text-muted">Source-labelled weather and indoor setpoints.</p>
            </div>
          </div>
          <Button variant="secondary" size="sm" icon="refresh" type="button" onClick={applyDemo}>
            Use example values
          </Button>
        </div>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {field("indoor_db_c", "Indoor dry-bulb", { unit: "°C", required: true })}
          {field("indoor_rh_pct", "Indoor relative humidity", { unit: "%", hint: "optional" })}
          {field("outdoor_db_c", "Outdoor dry-bulb", { unit: "°C", required: true })}
          {field("outdoor_wb_c", "Outdoor wet-bulb", { unit: "°C", hint: "optional" })}
          {field("outdoor_rh_pct", "Outdoor relative humidity", { unit: "%", hint: "optional" })}
        </div>
      </Card>

      <Card>
        <div className="mb-5 flex items-start gap-3">
          <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">
            <Icon name="wind" size={19} />
          </span>
          <div>
            <h2 className="text-lg font-extrabold tracking-[-0.02em] text-ink">Air exchange</h2>
            <p className="mt-0.5 text-xs text-muted">Optional; omitted values are reported, never invented.</p>
          </div>
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          {field("ventilation_lps_per_person", "Outdoor air per person", {
            unit: "L/s",
            hint: "leave blank to omit",
          })}
          {field("infiltration_ach", "Infiltration rate", {
            unit: "ACH",
            hint: "leave blank to omit",
          })}
        </div>
        <p className="mt-5 text-[11px] leading-relaxed text-muted">
          These components are included only when a rate <em>and</em> outdoor wet-bulb or relative humidity
          are provided. Otherwise the report states the omission explicitly.
        </p>
      </Card>

      {validation && (
        <Alert
          tone={validation.valid ? "success" : "danger"}
          title={validation.valid ? "Inputs passed validation" : "Validation found problems"}
          role={validation.valid ? "status" : "alert"}
        >
          {validation.valid ? (
            <span>
              All required fields are present and within range. No value was invented.
              {validation.omissions && validation.omissions.length > 0
                ? ` Not provided: ${validation.omissions.join(", ")}.`
                : ""}
            </span>
          ) : (
            <ul className="list-disc space-y-1 pl-4">
              {validation.error_messages.map((message, index) => (
                <li key={index}>{message}</li>
              ))}
            </ul>
          )}
        </Alert>
      )}

      {errors.length > 0 && (
        <Alert tone="danger" title="The assessment could not be completed" role="alert">
          <ul className="list-disc space-y-1 pl-4">
            {errors.map((message, index) => (
              <li key={index}>{message}</li>
            ))}
          </ul>
        </Alert>
      )}

      <div className="sticky bottom-4 z-20 flex flex-wrap gap-3 rounded-full border border-white/70 bg-white/85 p-2 shadow-float backdrop-blur-2xl">
        <Button type="button" icon={busy === "run" ? undefined : "bolt"} onClick={runAssessment} disabled={busy !== null} className="flex-1 sm:flex-none">
          {busy === "run" ? <Spinner className="text-white" /> : null}
          {busy === "run" ? "Calculating…" : "Run assessment"}
        </Button>
        <Button type="button" variant="secondary" icon={busy === "validate" ? undefined : "check"} onClick={checkInputs} disabled={busy !== null}>
          {busy === "validate" ? <Spinner /> : null}
          {busy === "validate" ? "Checking…" : "Check inputs only"}
        </Button>
        <span className="hidden items-center px-3 text-[11px] font-medium text-muted lg:inline-flex">
          Deterministic engine · no silent defaults
        </span>
      </div>
    </div>
  );
}
