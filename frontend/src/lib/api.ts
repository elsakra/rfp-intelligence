const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const API_KEY = process.env.NEXT_PUBLIC_API_KEY || "";

async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      "X-API-Key": API_KEY,
      ...options?.headers,
    },
  });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`API ${res.status}: ${body}`);
  }
  return res.json();
}

export interface Company {
  id: number;
  domain: string;
  name: string;
  employee_count: number | null;
  industry: string;
  hq_country: string;
  procurement_status: string;
  procurement_platform: string;
  procurement_url: string | null;
}

export interface Opportunity {
  id: number;
  company_id: number;
  title: string;
  summary: string | null;
  event_type: string;
  categories: string[];
  geography: string;
  due_date: string | null;
  posted_date: string | null;
  source_url: string | null;
  access_mode: string;
  status: string;
  ai_confidence: number | null;
  created_at: string | null;
  company_name?: string;
  company_domain?: string;
}

export interface Alert {
  id: number;
  user_id: string;
  opportunity_id: number;
  relevance_score: number;
  sent_at: string;
  channel: string;
  saved: boolean;
  dismissed: boolean;
}

export interface Stats {
  total_companies: number;
  total_opportunities: number;
  total_users: number;
  total_alerts: number;
  companies_by_status: Record<string, number>;
}

export const api = {
  companies: {
    list: (params?: Record<string, string>) => {
      const qs = new URLSearchParams(params).toString();
      return apiFetch<Company[]>(`/api/v1/companies?${qs}`);
    },
    get: (id: number) => apiFetch<Company>(`/api/v1/companies/${id}`),
    triggerDiscovery: (id: number) =>
      apiFetch(`/api/v1/companies/${id}/trigger-discovery`, { method: "POST" }),
  },
  opportunities: {
    list: (params?: Record<string, string>) => {
      const qs = new URLSearchParams(params).toString();
      return apiFetch<Opportunity[]>(`/api/v1/opportunities?${qs}`);
    },
    get: (id: number) => apiFetch<Opportunity>(`/api/v1/opportunities/${id}`),
    relevant: (userId: string) =>
      apiFetch<Opportunity[]>(`/api/v1/opportunities/relevant/${userId}`),
  },
  alerts: {
    list: (userId: string) => apiFetch<Alert[]>(`/api/v1/alerts/${userId}`),
    save: (id: number) => apiFetch(`/api/v1/alerts/${id}/save`, { method: "POST" }),
    dismiss: (id: number) =>
      apiFetch(`/api/v1/alerts/${id}/dismiss`, { method: "POST" }),
  },
  profiles: {
    get: (userId: string) => apiFetch(`/api/v1/profiles/${userId}`),
    create: (data: Record<string, unknown>) =>
      apiFetch(`/api/v1/profiles`, { method: "POST", body: JSON.stringify(data) }),
    update: (id: number, data: Record<string, unknown>) =>
      apiFetch(`/api/v1/profiles/${id}`, {
        method: "PUT",
        body: JSON.stringify(data),
      }),
  },
  billing: {
    checkout: (userId: string, plan: string) =>
      apiFetch<{ checkout_url: string }>(`/api/v1/billing/checkout`, {
        method: "POST",
        body: JSON.stringify({ user_id: userId, plan }),
      }),
  },
  admin: {
    stats: () => apiFetch<Stats>(`/api/v1/admin/stats`),
    reviewQueue: () => apiFetch(`/api/v1/admin/review-queue`),
    crawlJobs: () => apiFetch(`/api/v1/admin/crawl-jobs`),
  },
};
