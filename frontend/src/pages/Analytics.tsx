import { useEffect, useState } from "react";
import { api } from "../api/client";
import { StatCard } from "../components/StatCard";
import type { Analytics as AnalyticsData } from "../types";

export function AnalyticsPage() {
  const [data, setData] = useState<AnalyticsData | null>(null);

  useEffect(() => {
    api.analytics().then(setData);
  }, []);

  if (!data) return <div className="p-8 text-ghost-500">Loading analytics…</div>;

  return (
    <div className="p-8 max-w-5xl">
      <header className="mb-8">
        <h2 className="text-2xl font-semibold text-white">Analytics</h2>
        <p className="text-ghost-400 mt-1">Outreach performance overview</p>
      </header>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <StatCard label="Total leads" value={data.total_leads} />
        <StatCard label="Leads with phone" value={data.leads_with_phone} />
        <StatCard label="Emails sent" value={data.emails_sent} />
        <StatCard label="Calls logged" value={data.calls_logged} />
        <StatCard label="Drafts pending" value={data.drafts_pending} />
        <StatCard label="Open tasks" value={data.tasks_open} />
        <StatCard label="Tasks done" value={data.tasks_completed} />
        <StatCard label="Conversion rate" value={`${data.conversion_rate}%`} />
      </div>

      <section className="rounded-xl border border-ghost-800 bg-ghost-900/40 p-6">
        <h3 className="font-medium text-white mb-4">Leads by status</h3>
        <div className="space-y-3">
          {Object.entries(data.leads_by_status).map(([status, count]) => {
            const pct = data.total_leads
              ? Math.round((count / data.total_leads) * 100)
              : 0;
            return (
              <div key={status}>
                <div className="flex justify-between text-sm mb-1">
                  <span className="capitalize text-ghost-400">{status}</span>
                  <span className="text-ghost-200">
                    {count} ({pct}%)
                  </span>
                </div>
                <div className="h-2 rounded-full bg-ghost-800 overflow-hidden">
                  <div
                    className="h-full bg-accent rounded-full transition-all"
                    style={{ width: `${pct}%` }}
                  />
                </div>
              </div>
            );
          })}
          {Object.keys(data.leads_by_status).length === 0 && (
            <p className="text-sm text-ghost-500">No lead data yet.</p>
          )}
        </div>
      </section>
    </div>
  );
}
