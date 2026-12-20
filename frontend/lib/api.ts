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

let accessToken: string | null = null;
export function setAccessToken(token: string | null) {
  accessToken = token;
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

  // One transparent refresh attempt for expired access tokens.
  if (response.status === 401 && retry && !path.startsWith("/api/auth/")) {
    try {
      const refreshed = await request<TokenResponse>("/api/auth/refresh", { method: "POST", body: JSON.stringify({}) }, false);
      setAccessToken(refreshed.access_token);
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

export function errorMessages(error: unknown): string[] {
  if (error instanceof ApiError) {
    const detail = error.detail as { validation?: Validation; detail?: string } | null;
    if (detail?.validation?.error_messages?.length) return detail.validation.error_messages;
    if (detail?.validation?.issues?.length) {
      return detail.validation.issues.map(
        (issue) => `${issue.field}: ${issue.message}${issue.allowed_range ? ` (${issue.allowed_range})` : ""}`,
      );
    }
    if (typeof detail?.detail === "string") return [detail.detail];
  }
  return [error instanceof Error ? error.message : "Something went wrong. Please try again."];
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
    request<Record<string, Explanation>>(`/api/assessments/${id}/explanations/refresh`, {
      method: "POST",
    }),
  reportUrl: (id: string) => `${API_BASE}/api/assessments/${id}/report`,
};
