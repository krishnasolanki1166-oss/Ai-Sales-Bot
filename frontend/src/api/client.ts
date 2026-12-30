import type {
  Analytics,
  CallLog,
  EmailDraft,
  FollowUpTask,
  GmailStatus,
  Lead,
  LeadListResponse,
} from "../types";

const API = "/api";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API}${path}`, {
    headers: { "Content-Type": "application/json", ...options?.headers },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `Request failed: ${res.status}`);
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

export const api = {
  leads: {
    list: (params?: {
      status?: string;
      has_phone?: boolean;
      has_email?: boolean;
      search?: string;
    }) => {
      const q = new URLSearchParams();
      if (params?.status) q.set("status", params.status);
      if (params?.has_phone) q.set("has_phone", "true");
      if (params?.has_email) q.set("has_email", "true");
      if (params?.search) q.set("search", params.search);
      const qs = q.toString();
      return request<LeadListResponse>(`/leads${qs ? `?${qs}` : ""}`);
    },
    get: (id: number) => request<Lead>(`/leads/${id}`),
    update: (id: number, data: Partial<Lead>) =>
      request<Lead>(`/leads/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
    summarize: (id: number) =>
      request<Lead>(`/leads/${id}/summarize`, { method: "POST" }),
  },
  gmail: {
    status: () => request<GmailStatus>("/gmail/status"),
    auth: () => request<{ auth_url: string }>("/gmail/auth"),
    sync: () => request<{ created: number; updated: number }>("/gmail/sync", { method: "POST" }),
  },
  emails: {
    listDrafts: (leadId: number) => request<EmailDraft[]>(`/leads/${leadId}/emails/drafts`),
    createDraft: (leadId: number, draft_type: "reply" | "follow_up", instructions?: string) =>
      request<EmailDraft>(`/leads/${leadId}/emails/draft`, {
        method: "POST",
        body: JSON.stringify({ draft_type, instructions }),
      }),
    updateDraft: (draftId: number, data: { subject?: string; body?: string }) =>
      request<EmailDraft>(`/emails/drafts/${draftId}`, {
        method: "PATCH",
        body: JSON.stringify(data),
      }),
    sendDraft: (draftId: number) =>
      request<EmailDraft>(`/emails/drafts/${draftId}/send`, { method: "POST" }),
  },
  calls: {
    list: (leadId: number) => request<CallLog[]>(`/leads/${leadId}/calls`),
    script: (leadId: number) =>
      request<{ script: string; lead_id: number }>(`/leads/${leadId}/calls/script`, {
        method: "POST",
      }),
    log: (leadId: number, data: { outcome: string; notes: string; script?: string }) =>
      request<CallLog>(`/leads/${leadId}/calls`, {
        method: "POST",
        body: JSON.stringify(data),
      }),
  },
  tasks: {
    list: (params?: { status?: string; lead_id?: number }) => {
      const q = new URLSearchParams();
      if (params?.status) q.set("status", params.status);
      if (params?.lead_id) q.set("lead_id", String(params.lead_id));
      const qs = q.toString();
      return request<FollowUpTask[]>(`/tasks${qs ? `?${qs}` : ""}`);
    },
    create: (data: {
      lead_id?: number;
      title: string;
      description?: string;
      due_at?: string;
      priority?: string;
    }) => request<FollowUpTask>("/tasks", { method: "POST", body: JSON.stringify(data) }),
    update: (id: number, data: Partial<FollowUpTask>) =>
      request<FollowUpTask>(`/tasks/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
    delete: (id: number) => request<{ deleted: boolean }>(`/tasks/${id}`, { method: "DELETE" }),
  },
  analytics: () => request<Analytics>("/analytics"),
  outreach: {
    marketplaces: () =>
      request<{ marketplaces: Array<{ key: string; name: string; url: string; description: string }> }>(
        "/outreach/marketplaces",
      ),
    runWire: (data: {
      business: string;
      auto_send?: boolean;
      min_score?: number;
      max_leads?: number;
    }) =>
      request<{
        business: string;
        found: number;
        saved: number;
        emailed: number;
        skipped_no_email: number;
        below_min_score: number;
        auto_send: boolean;
        min_score: number;
        leads: Array<{
          id: number;
          source: string | null;
          title: string | null;
          score: number;
          email: string | null;
          outreach_status: string;
          error?: string;
        }>;
      }>("/outreach/wire/run", { method: "POST", body: JSON.stringify(data) }),
  },
};
