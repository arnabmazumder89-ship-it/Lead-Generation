import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

export async function api<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  const response = await fetch(`/api/v1${path}`, {
    method,
    headers: { "Content-Type": "application/json", "X-Radar": "1" },
    body: body === undefined ? undefined : JSON.stringify(body),
  }).catch(() => {
    throw new ApiError(0, "Can't reach the server. Check that the backend is running.");
  });
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = data?.detail;
    const message = Array.isArray(detail)
      ? detail.map((d) => `${d.loc?.at(-1) ?? "input"}: ${d.msg}`).join(". ")
      : detail ?? `The server returned an error (${response.status}).`;
    throw new ApiError(response.status, message);
  }
  return data as T;
}

export const useApi = <T,>(path: string, refetchInterval?: (data?: T) => number | false) =>
  useQuery<T, ApiError>({
    queryKey: [path],
    queryFn: () => api<T>(path),
    placeholderData: (previous) => previous,
    refetchInterval: refetchInterval ? (q) => refetchInterval(q.state.data) : undefined,
  });

/** A change to anything can move scores and gates, so refresh everything on screen. */
export const useChange = <V = void, T = unknown>(run: (input: V) => Promise<T>) => {
  const client = useQueryClient();
  return useMutation<T, ApiError, V>({ mutationFn: run, onSettled: () => client.invalidateQueries() });
};

export const useUser = () => useApi<{ email: string }>("/auth/me");

export const useLogout = () =>
  useMutation({
    mutationFn: () => api("/auth/logout", "POST"),
    onSuccess: () => window.location.assign("/login"),
  });

// ---------------------------------------------------------------- types

export interface Row {
  id: string;
  title: string;
  company: string;
  is_demo: boolean;
  url: string;
  location: string;
  workplace: string;
  employment_type: string;
  geography: string;
  engagement: string;
  excluded: boolean;
  is_pitch: boolean;
  status: string;
  score: number | null;
  last_verified_at: string;
  stale: boolean;
  pay: { min: string | null; max: string | null; currency: string | null; unit: string | null } | null;
}

export interface Draft {
  id: string;
  opportunity_id: string;
  title: string;
  company: string;
  is_demo: boolean;
  revision_no: number;
  subject: string;
  body: string;
  author: string;
  content_hash: string;
  created_at: string;
  blockers: { code: string; message: string }[];
}

export interface Detail extends Row {
  company_id: string;
  do_not_contact: boolean;
  description: string;
  trust_level: string;
  captured_at: string;
  match: {
    score: number;
    components: Record<string, number>;
    weights: Record<string, number>;
    requirements: { skill: string; must_have: boolean; matched: boolean }[];
    missing: string[];
    version: string;
  } | null;
  evidence: { id: string; purpose: string; note: string; excerpt: string }[];
  clearance: string;
  clearance_reviews: {
    id: string;
    state: string;
    scope: string;
    note: string;
    reviewed_at: string;
    expires_at: string | null;
    revoked_at: string | null;
  }[];
  draft: Draft | null;
}

export interface Source {
  id: string;
  company: string;
  kind: string;
  board: string;
  enabled: boolean;
  reviewed_at: string | null;
  disabled_reason: string | null;
  terms_url: string;
}

export interface Prospect {
  id: string;
  url: string;
  title: string;
  company_name: string;
  snippet: string;
  location: string;
  origin: string;
  kind: string | null;
  board: string | null;
  posted_at: string | null;
  geography: string | null;
  engagement: string | null;
  pitch: { skills: string[]; early: boolean } | null;
}

export interface Run {
  id: string;
  company: string;
  kind: string;
  status: string;
  attempts: number;
  counts: Record<string, number> | null;
  error: string | null;
  created_at: string;
  next_attempt_at: string | null;
}

export interface Profile {
  display_name: string;
  max_hours_per_week: number;
  full_time_allowed: boolean;
  outside_work_approved: boolean;
  cv: {
    created_at: string;
    text: string;
    claims: { id: string; skill: string; source_span: string; status: string }[];
  } | null;
}
