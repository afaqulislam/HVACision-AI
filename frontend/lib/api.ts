import type {
  AskAnswer,
  AssessmentRecord,
  Explanation,
  Project,
  ReferenceOptions,
  Validation,
} from "./types";

const configuredApi = process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "");
// In production, a missing value means "same origin". Set NEXT_PUBLIC_API_URL
// at build time when the FastAPI project lives on its own Vercel domain.
export const API_BASE =
  configuredApi ?? (process.env.NODE_ENV === "production" ? "" : "http://localhost:8000");

const TOKEN_KEY = "hv_access_token";

// Keep the access token for the lifetime of the browser tab. The httpOnly
// refresh cookie remains the source of truth; this only avoids losing the
// session between client-side navigations and page reloads.
let accessToken: string | null = null;
if (typeof window !== "undefined") {
  try {
    accessToken = window.sessionStorage.getItem(TOKEN_KEY);
  } catch {
    accessToken = null;
  }
}

export function setAccessToken(token: string | null) {
  accessToken = token;
  if (typeof window !== "undefined") {
    try {
      if (token) window.sessionStorage.setItem(TOKEN_KEY, token);
      else window.sessionStorage.removeItem(TOKEN_KEY);
    } catch {
      // Storage can be disabled; in-memory auth still works.
    }
  }
}

// Avoid a refresh storm when several requests fail at the same time.
let refreshInFlight: Promise<TokenResponse> | null = null;
function refreshAccessToken(): Promise<TokenResponse> {
  if (!refreshInFlight) {
    refreshInFlight = request<TokenResponse>(
      "/api/auth/refresh",
      { method: "POST", body: JSON.stringify({}) },
      false,
    )
      .then((tokens) => {
        setAccessToken(tokens.access_token);
        return tokens;
      })
      .finally(() => {
        refreshInFlight = null;
      });
  }
  return refreshInFlight;
}

const REFRESH_EXEMPT = [
  "/api/auth/login",
  "/api/auth/register",
  "/api/auth/refresh",
  "/api/auth/logout",
];

// Binary responses (PDF/JSON exports) cannot go through a plain <a href>:
// that navigation sends cookies only, so a cross-domain backend rejects it.
// Fetch them with the same Bearer token as every other API call.
async function requestBlob(path: string, retry = true, accept = "application/pdf,application/json"): Promise<Blob> {
  const headers = new Headers();
  headers.set("Accept", accept);
  if (accessToken) headers.set("Authorization", `Bearer ${accessToken}`);

  const response = await fetch(`${API_BASE}${path}`, {
    method: "GET",
    cache: "no-store",
    credentials: "include",
    headers,
  });

  if (response.status === 401 && retry && !REFRESH_EXEMPT.some((p) => path.startsWith(p))) {
    try {
      await refreshAccessToken();
      return await requestBlob(path, false);
    } catch {
      setAccessToken(null);
    }
  }

  if (!response.ok) {
    const text = await response.text();
    let detail: unknown = text;
    try {
      detail = text ? JSON.parse(text) : null;
    } catch {
      // keep raw text
    }
    throw new ApiError(response.status, detail, `Request failed (${response.status})`);
  }
  return await response.blob();
}

export class ApiError extends Error {
  status: number;
  detail: unknown;

  constructor(status: number, detail: unknown, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

async function request<T>(path: string, options: RequestInit = {}, retry = true): Promise<T> {
  const method = (options.method ?? "GET").toUpperCase();
  const headers = new Headers(options.headers ?? {});
  headers.set("Content-Type", "application/json");
  // Required by the backend CSRF middleware for cookie-authenticated writes.
  if (!["GET", "HEAD", "OPTIONS"].includes(method)) {
    headers.set("X-Requested-With", "XMLHttpRequest");
  }
  if (accessToken) {
    headers.set("Authorization", `Bearer ${accessToken}`);
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    cache: "no-store",
    credentials: "include",
    headers,
  });

  // One transparent refresh attempt for expired access tokens. Only the
  // credential endpoints themselves are exempt; /api/auth/me must be allowed
  // to refresh, otherwise every page reload logs the user out.
  if (response.status === 401 && retry && !REFRESH_EXEMPT.some((p) => path.startsWith(p))) {
    try {
      await refreshAccessToken();
      return request<T>(path, options, false);
    } catch {
      setAccessToken(null);
    }
  }

  if (response.status === 204) {
    return undefined as T;
  }

  const raw = await response.text();
  let detail: unknown = raw;
  try {
    detail = raw ? JSON.parse(raw) : null;
  } catch {
    // keep the raw text
  }

  if (!response.ok) {
    throw new ApiError(response.status, detail, `Request failed (${response.status})`);
  }

  return detail as T;
}

// Raw provider diagnostics must never be rendered in the UI, even when an
// older backend or a proxy returns them. They belong in server logs only.
export const AI_UNAVAILABLE_MESSAGE =
  "AI explanations are temporarily unavailable. The saved numbers and deterministic notes below are still valid.";
const RAW_AI_DIAGNOSTIC = /HTTP\s*\d|attempt\s*\d|UNAVAILABLE|high demand|generativelanguage|AI provider unavailable/i;

export function safePublicMessage(message?: string | null): string | undefined {
  if (!message) return undefined;
  return RAW_AI_DIAGNOSTIC.test(message) ? AI_UNAVAILABLE_MESSAGE : message;
}

function friendlyStatusMessage(status: number): string {
  if (status === 401) return "Your session has expired. Please sign in again.";
  if (status === 403) return "You do not have permission to do this.";
  if (status === 404) return "The requested item could not be found.";
  if (status === 409) return "This action conflicts with an existing record.";
  if (status === 422) return "Please review the highlighted fields and try again.";
  if (status === 429) return "Too many requests. Please wait a moment and try again.";
  if (status >= 500) return "The service is temporarily unavailable. Please try again.";
  return "We could not complete that request. Please try again.";
}

export function errorMessages(error: unknown): string[] {
  if (error instanceof ApiError) {
    const detail = error.detail as { validation?: Validation; detail?: string } | null;
    if (detail?.validation?.error_messages?.length) return detail.validation.error_messages;
    if (detail?.validation?.issues?.length) {
      return detail.validation.issues.map(
        (issue) => `${issue.field}: ${issue.message}${issue.allowed_range ? ` (${issue.allowed_range})` : ""}`,
      );
    }
    if (typeof detail?.detail === "string") {
      const safe = safePublicMessage(detail.detail);
      if (safe) return [safe];
      const raw = detail.detail.trim();
      if (/request failed|^\d{3}$|authentication required/i.test(raw)) return [friendlyStatusMessage(error.status)];
      return [raw];
    }
    return [friendlyStatusMessage(error.status)];
  }
  const safe = safePublicMessage(error instanceof Error ? error.message : null);
  if (safe) return [safe];
  if (error instanceof Error && /request failed|authentication required/i.test(error.message)) {
    return ["We could not complete that request. Please try again."];
  }
  return [error instanceof Error && error.message && !/failed \(\d+\)/i.test(error.message)
    ? error.message
    : "We could not complete that request. Please try again."];
}

export type AuthUser = {
  id: string;
  name: string;
  email: string;
  is_admin: boolean;
  created_at: string | null;
};

export type TokenResponse = {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: AuthUser;
};

export const api = {
  register: (payload: { name: string; email: string; password: string }) =>
    request<TokenResponse>("/api/auth/register", { method: "POST", body: JSON.stringify(payload) }),
  login: (payload: { email: string; password: string }) =>
    request<TokenResponse>("/api/auth/login", { method: "POST", body: JSON.stringify(payload) }),
  logout: () => request<void>("/api/auth/logout", { method: "POST" }),
  me: () => request<AuthUser>("/api/auth/me"),
  refresh: () => request<TokenResponse>("/api/auth/refresh", { method: "POST", body: JSON.stringify({}) }),
  publicConfig: () =>
    request<{ allow_signup: boolean; guest_access: boolean; engineering_approval: { approved: boolean }; reference_version: string }>("/api/system/config"),
  listProjects: () => request<{ total: number; items: Project[] }>("/api/projects"),
  createProject: (payload: {
    project_name: string;
    building_type: string;
    location: string;
  }) =>
    request<Project>("/api/projects", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  deleteProject: (id: string) => request<void>(`/api/projects/${id}`, { method: "DELETE" }),
  getProject: (id: string) =>
    request<Project & { assessments: AssessmentRecord[] }>(`/api/projects/${id}`),
  referenceOptions: () => request<ReferenceOptions>("/api/reference/options"),
  aiStatus: () =>
    request<{ available: boolean; reason?: string; provider?: string }>("/api/ai/status"),
  validate: (payload: Record<string, unknown>) =>
    request<{ valid: boolean; validation: Validation }>("/api/assessments/validate", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  createAssessment: (payload: Record<string, unknown>) =>
    request<AssessmentRecord>("/api/assessments", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getAssessment: (id: string) => request<AssessmentRecord>(`/api/assessments/${id}`),
  ask: (id: string, question: string) =>
    request<AskAnswer>(`/api/assessments/${id}/ask`, {
      method: "POST",
      body: JSON.stringify({ question }),
    }),
  refreshExplanations: (id: string) =>
    request<{ status?: string; explanations?: Record<string, Explanation>; job_ids?: string[] } | Record<string, Explanation>>(
      `/api/assessments/${id}/explanations/refresh`,
      { method: "POST" },
    ),
  reportUrl: (id: string) => `${API_BASE}/api/assessments/${id}/report`,
  downloadReport: async (id: string) => {
    const blob = await requestBlob(`/api/assessments/${id}/report`, true, "application/pdf");
    const url = URL.createObjectURL(blob);
    try {
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = `hvacision-assessment-${id.slice(0, 8)}.pdf`;
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
    } finally {
      // Give the browser time to start the download before releasing the URL.
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    }
  },
  downloadJson: async (id: string) => {
    const blob = await requestBlob(`/api/assessments/${id}/export`, true, "application/json");
    const url = URL.createObjectURL(blob);
    try {
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = `hvacision-assessment-${id.slice(0, 8)}.json`;
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
    } finally {
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    }
  },
};
