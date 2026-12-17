import { getSupabaseBrowserClient, isSupabaseConfigured } from "./supabase";

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/+$/, "") || "http://localhost:8000/api/v1";

export interface ApiErrorShape {
  error?: {
    code?: string;
    message?: string;
    request_id?: string;
    details?: unknown;
  };
}

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(status: number, message: string, code = "API_ERROR") {
    super(message);
    this.status = status;
    this.code = code;
  }
}

export function getDevAuthHeaders(): Record<string, string> {
  if (typeof window === "undefined") return {};
  if (isSupabaseConfigured()) return {};
  const raw = window.localStorage.getItem("careerpilot_dev_session");
  if (!raw) return {};
  try {
    const parsed = JSON.parse(raw) as { id?: string; email?: string };
    if (parsed.id && parsed.email) {
      return {
        "X-Dev-User-Id": parsed.id,
        "X-Dev-User-Email": parsed.email,
      };
    }
  } catch {
    return {};
  }
  return {};
}

export async function getAuthHeaders(): Promise<Record<string, string>> {
  const supabase = getSupabaseBrowserClient();
  if (supabase) {
    const { data } = await supabase.auth.getSession();
    const token = data.session?.access_token;
    if (token) {
      return { Authorization: `Bearer ${token}` };
    }
  }
  return getDevAuthHeaders();
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const authHeaders = await getAuthHeaders();
  const isForm = typeof FormData !== "undefined" && options.body instanceof FormData;
  const headers: Record<string, string> = {
    ...authHeaders,
    ...(isForm ? {} : { "Content-Type": "application/json" }),
    ...((options.headers as Record<string, string>) || {}),
  };

  const resp = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  if (!resp.ok) {
    let msg = `Request failed (${resp.status})`;
    let code = `HTTP_${resp.status}`;
    try {
      const errJson = (await resp.json()) as ApiErrorShape;
      if (errJson?.error?.message) msg = errJson.error.message;
      if (errJson?.error?.code) code = errJson.error.code;
    } catch {
      // ignore non-json body
    }
    throw new ApiError(resp.status, msg, code);
  }

  return (await resp.json()) as T;
}
