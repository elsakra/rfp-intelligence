"use client";

import { useEffect, useState } from "react";
import { api, type Opportunity } from "@/lib/api";
import {
  Search,
  Calendar,
  MapPin,
  Tag,
  ExternalLink,
  Filter,
} from "lucide-react";

export default function OpportunitiesPage() {
  const [opportunities, setOpportunities] = useState<Opportunity[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [eventType, setEventType] = useState("");

  useEffect(() => {
    loadOpportunities();
  }, [eventType]);

  async function loadOpportunities() {
    setLoading(true);
    try {
      const params: Record<string, string> = { limit: "50" };
      if (search) params.search = search;
      if (eventType) params.event_type = eventType;
      const data = await api.opportunities.list(params);
      setOpportunities(data);
    } catch {
      // API not connected
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="max-w-4xl">
      <h1 className="text-2xl font-bold">Opportunities</h1>
      <p className="mt-1 text-sm text-[var(--muted)]">
        Browse all discovered procurement opportunities
      </p>

      <div className="mt-6 flex items-center gap-3">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            loadOpportunities();
          }}
          className="relative flex-1"
        >
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[var(--muted)]" />
          <input
            type="text"
            placeholder="Search opportunities..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full rounded-lg border border-[var(--border)] bg-[var(--card)] py-2 pl-9 pr-3 text-sm outline-none focus:ring-2 focus:ring-[var(--primary)]"
          />
        </form>
        <select
          value={eventType}
          onChange={(e) => setEventType(e.target.value)}
          className="rounded-lg border border-[var(--border)] bg-[var(--card)] px-3 py-2 text-sm outline-none"
        >
          <option value="">All Types</option>
          <option value="rfp">RFP</option>
          <option value="rfq">RFQ</option>
          <option value="rfi">RFI</option>
          <option value="auction">Auction</option>
          <option value="renewal">Renewal</option>
        </select>
      </div>

      <div className="mt-6 space-y-3">
        {loading ? (
          <p className="text-sm text-[var(--muted)]">Loading...</p>
        ) : opportunities.length === 0 ? (
          <div className="rounded-xl border border-[var(--border)] bg-[var(--card)] p-8 text-center text-sm text-[var(--muted)]">
            No opportunities found.
          </div>
        ) : (
          opportunities.map((opp) => (
            <div
              key={opp.id}
              className="rounded-xl border border-[var(--border)] bg-[var(--card)] p-5 hover:border-[var(--primary)] transition"
            >
              <div className="flex items-start justify-between gap-4">
                <div className="flex-1">
                  <div className="flex items-center gap-2 text-xs">
                    <span className="rounded bg-[var(--accent)] px-2 py-0.5 font-medium text-[var(--primary)] uppercase">
                      {opp.event_type}
                    </span>
                    <span className="text-[var(--muted)]">
                      {opp.company_name || `Company #${opp.company_id}`}
                    </span>
                    {opp.access_mode !== "public" && (
                      <span className="rounded bg-yellow-100 px-2 py-0.5 text-yellow-700 dark:bg-yellow-900 dark:text-yellow-300">
                        {opp.access_mode}
                      </span>
                    )}
                  </div>
                  <h3 className="mt-2 font-semibold">{opp.title}</h3>
                  {opp.summary && (
                    <p className="mt-1 text-sm text-[var(--muted)]">{opp.summary}</p>
                  )}
                  <div className="mt-3 flex flex-wrap items-center gap-4 text-xs text-[var(--muted)]">
                    {opp.due_date && (
                      <span className="flex items-center gap-1">
                        <Calendar className="h-3 w-3" /> Due: {opp.due_date}
                      </span>
                    )}
                    {opp.geography && (
                      <span className="flex items-center gap-1">
                        <MapPin className="h-3 w-3" /> {opp.geography}
                      </span>
                    )}
                    {opp.categories.length > 0 && (
                      <span className="flex items-center gap-1">
                        <Tag className="h-3 w-3" />{" "}
                        {opp.categories.slice(0, 4).join(", ")}
                      </span>
                    )}
                    {opp.ai_confidence != null && (
                      <span>
                        Confidence: {Math.round(opp.ai_confidence * 100)}%
                      </span>
                    )}
                  </div>
                </div>
                {opp.source_url && (
                  <a
                    href={opp.source_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="shrink-0 rounded-lg border border-[var(--border)] p-2 hover:bg-[var(--accent)] transition"
                  >
                    <ExternalLink className="h-4 w-4 text-[var(--muted)]" />
                  </a>
                )}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
