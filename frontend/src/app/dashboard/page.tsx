"use client";

import { useEffect, useState } from "react";
import { supabase } from "@/lib/supabase";
import { api, type Opportunity } from "@/lib/api";
import {
  Bell,
  Building2,
  FileText,
  TrendingUp,
  ExternalLink,
  Calendar,
  MapPin,
  Tag,
} from "lucide-react";

export default function DashboardFeedPage() {
  const [opportunities, setOpportunities] = useState<Opportunity[]>([]);
  const [loading, setLoading] = useState(true);
  const [stats, setStats] = useState({
    total_companies: 0,
    total_opportunities: 0,
    total_alerts: 0,
  });

  useEffect(() => {
    loadData();
  }, []);

  async function loadData() {
    try {
      const [opps, statsData] = await Promise.all([
        api.opportunities.list({ limit: "20" }),
        api.admin.stats().catch(() => ({
          total_companies: 0,
          total_opportunities: 0,
          total_users: 0,
          total_alerts: 0,
          companies_by_status: {},
        })),
      ]);
      setOpportunities(opps);
      setStats(statsData);
    } catch {
      // API not connected yet
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="max-w-4xl">
      <h1 className="text-2xl font-bold">Dashboard</h1>
      <p className="mt-1 text-sm text-[var(--muted)]">
        Your procurement opportunity feed
      </p>

      {/* Stats */}
      <div className="mt-6 grid grid-cols-3 gap-4">
        {[
          { label: "Companies Tracked", value: stats.total_companies, icon: Building2 },
          { label: "Active Opportunities", value: stats.total_opportunities, icon: FileText },
          { label: "Alerts Sent", value: stats.total_alerts, icon: Bell },
        ].map((s) => (
          <div
            key={s.label}
            className="rounded-xl border border-[var(--border)] bg-[var(--card)] p-4"
          >
            <div className="flex items-center gap-2 text-sm text-[var(--muted)]">
              <s.icon className="h-4 w-4" />
              {s.label}
            </div>
            <div className="mt-2 text-2xl font-bold">
              {s.value.toLocaleString()}
            </div>
          </div>
        ))}
      </div>

      {/* Opportunity feed */}
      <h2 className="mt-10 text-lg font-semibold">Latest Opportunities</h2>
      <div className="mt-4 space-y-3">
        {loading ? (
          <div className="text-sm text-[var(--muted)]">Loading...</div>
        ) : opportunities.length === 0 ? (
          <div className="rounded-xl border border-[var(--border)] bg-[var(--card)] p-8 text-center">
            <FileText className="mx-auto h-8 w-8 text-[var(--muted)]" />
            <p className="mt-3 text-sm text-[var(--muted)]">
              No opportunities yet. They will appear here once the crawler discovers them.
            </p>
          </div>
        ) : (
          opportunities.map((opp) => (
            <OpportunityCard key={opp.id} opportunity={opp} />
          ))
        )}
      </div>
    </div>
  );
}

function OpportunityCard({ opportunity }: { opportunity: Opportunity }) {
  const eventTypeColors: Record<string, string> = {
    rfp: "bg-blue-100 text-blue-700 dark:bg-blue-900 dark:text-blue-300",
    rfq: "bg-green-100 text-green-700 dark:bg-green-900 dark:text-green-300",
    rfi: "bg-yellow-100 text-yellow-700 dark:bg-yellow-900 dark:text-yellow-300",
    auction: "bg-purple-100 text-purple-700 dark:bg-purple-900 dark:text-purple-300",
    renewal: "bg-orange-100 text-orange-700 dark:bg-orange-900 dark:text-orange-300",
    other: "bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-300",
  };

  return (
    <div className="rounded-xl border border-[var(--border)] bg-[var(--card)] p-5 hover:border-[var(--primary)] transition">
      <div className="flex items-start justify-between gap-4">
        <div className="flex-1">
          <div className="flex items-center gap-2">
            <span
              className={`rounded px-2 py-0.5 text-xs font-medium uppercase ${
                eventTypeColors[opportunity.event_type] || eventTypeColors.other
              }`}
            >
              {opportunity.event_type}
            </span>
            {opportunity.company_name && (
              <span className="text-xs text-[var(--muted)]">
                {opportunity.company_name}
              </span>
            )}
          </div>
          <h3 className="mt-2 font-semibold">{opportunity.title}</h3>
          {opportunity.summary && (
            <p className="mt-1 text-sm text-[var(--muted)] line-clamp-2">
              {opportunity.summary}
            </p>
          )}
          <div className="mt-3 flex flex-wrap items-center gap-3 text-xs text-[var(--muted)]">
            {opportunity.due_date && (
              <span className="flex items-center gap-1">
                <Calendar className="h-3 w-3" />
                Due: {opportunity.due_date}
              </span>
            )}
            {opportunity.geography && (
              <span className="flex items-center gap-1">
                <MapPin className="h-3 w-3" />
                {opportunity.geography}
              </span>
            )}
            {opportunity.categories.length > 0 && (
              <span className="flex items-center gap-1">
                <Tag className="h-3 w-3" />
                {opportunity.categories.slice(0, 3).join(", ")}
              </span>
            )}
          </div>
        </div>
        {opportunity.source_url && (
          <a
            href={opportunity.source_url}
            target="_blank"
            rel="noopener noreferrer"
            className="shrink-0 rounded-lg border border-[var(--border)] p-2 hover:bg-[var(--accent)] transition"
          >
            <ExternalLink className="h-4 w-4 text-[var(--muted)]" />
          </a>
        )}
      </div>
    </div>
  );
}
