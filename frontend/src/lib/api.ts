
const API_BASE =
  import.meta.env.VITE_API_URL ||
  "http://127.0.0.1:8000";

export type Decision = "allow" | "review" | "block";

export interface Health {
  status: string;
  service: string;
  database: string;
  ml_enabled: boolean;
  mode: string;
}

export interface Statistics {
  total: number;
  allow: number;
  review: number;
  block: number;
}

export interface Violation {
  policy_id: string;
  severity: string;
  description: string;
  evidence: string;
}

export interface AuditResult {
  event_id: string;
  call_id: string;
  decision: Decision;
  violations: Violation[];
  processed_at: string;
  processing_time_ms: number;
  ml_label: string | null;
  ml_confidence: number | null;
  ml_status: string;
  ml_advisory: string;
}

export interface ConversationEvent {
  event_id: string;
  call_id: string;
  sequence: number;
  timestamp: string;
  event_type: string;
  text: string;
  metadata: Record<string, unknown>;
}

export interface CallState {
  call_id: string;
  status: string;
  identity_verified: boolean;
  last_sequence: number;
  last_timestamp: string | null;
}

export interface Policy {
  name: string;
  severity: string;
  decision: Decision;
}

export interface PolicyRegistry {
  version: string;
  name: string;
  settings: {
    timezone: string;
    calling_start_hour: number;
    calling_end_hour: number;
  };
  policies: Record<string, Policy>;
}

export interface AuditResponse {
  total: number;
  records: AuditResult[];
}

export interface SimulationResult {
  total: number;
  passed: number;
  failed: number;
  pass_rate: number;
  mode: string;
  scenarios: unknown[];
}

async function request<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const headers = new Headers(options.headers);

  if (options.body) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
    signal: options.signal ?? AbortSignal.timeout(15000),
  });

  if (!response.ok) {
    const error = await response.json().catch(() => null);

    throw new Error(
      typeof error?.detail === "string"
        ? error.detail
        : `Request failed (${response.status})`
    );
  }

  return response.json() as Promise<T>;
}

export const api = {
  health: () =>
    request<Health>("/api/health"),

  statistics: () =>
    request<Statistics>("/api/statistics"),

  audit: (limit = 100, callId?: string) => {
    const params = new URLSearchParams({
      limit: String(limit),
    });

    if (callId) {
      params.set("call_id", callId);
    }

    return request<AuditResponse>(
      `/api/audit?${params.toString()}`
    );
  },

  policies: () =>
    request<PolicyRegistry>("/api/policies"),

  benchmarks: () =>
    request<Record<string, unknown>>("/api/benchmarks"),

  call: (callId: string) =>
    request<CallState>(
      `/api/calls/${encodeURIComponent(callId)}`
    ),

  registerAccount: (
    callId: string,
    outstanding: number,
    discount: number
  ) =>
    request<{ status: string; call_id: string }>(
      "/api/accounts",
      {
        method: "POST",
        body: JSON.stringify({
          call_id: callId,
          outstanding_paise: outstanding,
          max_discount_paise: discount,
        }),
      }
    ),

  processEvent: (event: ConversationEvent) =>
    request<AuditResult>("/api/events", {
      method: "POST",
      body: JSON.stringify(event),
    }),

  simulate: () =>
    request<SimulationResult>("/api/simulate", {
      method: "POST",
    }),
};
