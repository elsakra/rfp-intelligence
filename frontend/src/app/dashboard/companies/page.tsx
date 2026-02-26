"use client";

import { useEffect, useState } from "react";
import { api, type Company } from "@/lib/api";
import { Search, Building2, Globe, Users, RefreshCw } from "lucide-react";

const STATUS_BADGES: Record<string, { label: string; className: string }> = {
  unknown: { label: "Unknown", className: "bg-gray-100 text-gray-600 dark:bg-gray-800 dark:text-gray-400" },
  no_signal: { label: "No Signal", className: "bg-red-100 text-red-600 dark:bg-red-900 dark:text-red-300" },
  registration_only: { label: "Registration", className: "bg-yellow-100 text-yellow-700 dark:bg-yellow-900 dark:text-yellow-300" },
  portal_detected: { label: "Portal", className: "bg-blue-100 text-blue-700 dark:bg-blue-900 dark:text-blue-300" },
  public_opportunities: { label: "Opportunities", className: "bg-green-100 text-green-700 dark:bg-green-900 dark:text-green-300" },
};

export default function CompaniesPage() {
  const [companies, setCompanies] = useState<Company[]>([]);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadCompanies();
  }, [statusFilter]);

  async function loadCompanies() {
    setLoading(true);
    try {
      const params: Record<string, string> = { limit: "100" };
      if (statusFilter) params.status = statusFilter;
      if (search) params.search = search;
      const data = await api.companies.list(params);
      setCompanies(data);
    } catch {
      // API not connected
    } finally {
      setLoading(false);
    }
  }

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    loadCompanies();
  };

  const triggerDiscovery = async (id: number) => {
    try {
      await api.companies.triggerDiscovery(id);
      alert("Discovery crawl enqueued");
    } catch {
      alert("Failed to trigger discovery");
    }
  };

  return (
    <div className="max-w-5xl">
      <h1 className="text-2xl font-bold">Companies</h1>
      <p className="mt-1 text-sm text-[var(--muted)]">
        Browse the company universe and their procurement profiles
      </p>

      {/* Filters */}
      <div className="mt-6 flex items-center gap-3">
        <form onSubmit={handleSearch} className="relative flex-1">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[var(--muted)]" />
          <input
            type="text"
            placeholder="Search by name or domain..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full rounded-lg border border-[var(--border)] bg-[var(--card)] py-2 pl-9 pr-3 text-sm outline-none focus:ring-2 focus:ring-[var(--primary)]"
          />
        </form>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-lg border border-[var(--border)] bg-[var(--card)] px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-[var(--primary)]"
        >
          <option value="">All Statuses</option>
          <option value="unknown">Unknown</option>
          <option value="no_signal">No Signal</option>
          <option value="registration_only">Registration Only</option>
          <option value="portal_detected">Portal Detected</option>
          <option value="public_opportunities">Public Opportunities</option>
        </select>
      </div>

      {/* Table */}
      <div className="mt-6 overflow-hidden rounded-xl border border-[var(--border)]">
        <table className="w-full text-sm">
          <thead className="bg-[var(--card)] text-left text-xs text-[var(--muted)]">
            <tr>
              <th className="px-4 py-3 font-medium">Company</th>
              <th className="px-4 py-3 font-medium">Industry</th>
              <th className="px-4 py-3 font-medium">Employees</th>
              <th className="px-4 py-3 font-medium">Status</th>
              <th className="px-4 py-3 font-medium">Platform</th>
              <th className="px-4 py-3 font-medium"></th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[var(--border)]">
            {loading ? (
              <tr>
                <td colSpan={6} className="px-4 py-8 text-center text-[var(--muted)]">
                  Loading...
                </td>
              </tr>
            ) : companies.length === 0 ? (
              <tr>
                <td colSpan={6} className="px-4 py-8 text-center text-[var(--muted)]">
                  No companies found. Upload a CSV to get started.
                </td>
              </tr>
            ) : (
              companies.map((c) => {
                const badge = STATUS_BADGES[c.procurement_status] || STATUS_BADGES.unknown;
                return (
                  <tr key={c.id} className="hover:bg-[var(--accent)] transition">
                    <td className="px-4 py-3">
                      <div className="font-medium">{c.name || c.domain}</div>
                      <div className="text-xs text-[var(--muted)]">{c.domain}</div>
                    </td>
                    <td className="px-4 py-3 text-[var(--muted)]">{c.industry || "—"}</td>
                    <td className="px-4 py-3 text-[var(--muted)]">
                      {c.employee_count?.toLocaleString() || "—"}
                    </td>
                    <td className="px-4 py-3">
                      <span className={`rounded px-2 py-0.5 text-xs font-medium ${badge.className}`}>
                        {badge.label}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-[var(--muted)]">
                      {c.procurement_platform !== "none" ? c.procurement_platform : "—"}
                    </td>
                    <td className="px-4 py-3">
                      <button
                        onClick={() => triggerDiscovery(c.id)}
                        className="rounded p-1.5 hover:bg-[var(--accent)] transition"
                        title="Run discovery crawl"
                      >
                        <RefreshCw className="h-4 w-4 text-[var(--muted)]" />
                      </button>
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
