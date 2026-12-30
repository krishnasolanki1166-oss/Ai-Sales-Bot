import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import { StatCard } from "../components/StatCard";
import { StatusBadge } from "../components/StatusBadge";
import type { Analytics, Lead } from "../types";

export function Dashboard() {
  const [analytics, setAnalytics] = useState<Analytics | null>(null);
  const [recentLeads, setRecentLeads] = useState<Lead[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.analytics(), api.leads.list()])
      .then(([a, l]) => {
        setAnalytics(a);
        setRecentLeads(l.items.slice(0, 5));
      })
      .catch((e) => setError(e.message));
  }, []);

  return (
    <div className="p-8 max-w-6xl">
      <header className="mb-8">
        <h2 className="text-2xl font-semibold text-white">Dashboard</h2>
        <p className="text-ghost-400 mt-1">
          Inbound leads from Gmail — review, reply, and follow up.
        </p>
      </header>

      {error && (
        <div className="mb-6 p-4 rounded-lg bg-red-500/10 border border-red-500/30 text-red-300 text-sm">
          {error}
        </div>
      )}

      {analytics && (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          <StatCard label="Total leads" value={analytics.total_leads} />
          <StatCard label="With phone" value={analytics.leads_with_phone} />
          <StatCard
            label="Conversion"
            value={`${analytics.conversion_rate}%`}
            hint="Contacted + engaged"
          />
          <StatCard label="Open tasks" value={analytics.tasks_open} />
        </div>
      )}

      <div className="grid lg:grid-cols-2 gap-6">
        <section className="rounded-xl border border-ghost-800 bg-ghost-900/40 p-5">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-medium text-white">Recent leads</h3>
            <Link to="/leads" className="text-sm text-accent hover:text-accent-hover">
              View all →
            </Link>
          </div>
          {recentLeads.length === 0 ? (
            <p className="text-sm text-ghost-500">
              No leads yet. Connect Gmail and sync from Settings.
            </p>
          ) : (
            <ul className="space-y-3">
              {recentLeads.map((lead) => (
                <li key={lead.id}>
                  <Link
                    to={`/leads/${lead.id}`}
                    className="block p-3 rounded-lg hover:bg-ghost-800 transition-colors"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <p className="font-medium text-ghost-200">{lead.sender_name}</p>
                        <p className="text-xs text-ghost-500 truncate">{lead.subject}</p>
                      </div>
                      <StatusBadge status={lead.status} />
                    </div>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>

        {analytics && (
          <section className="rounded-xl border border-ghost-800 bg-ghost-900/40 p-5">
            <h3 className="font-medium text-white mb-4">Pipeline</h3>
            <ul className="space-y-2 text-sm">
              <li className="flex justify-between">
                <span className="text-ghost-400">Emails sent</span>
                <span className="text-ghost-200">{analytics.emails_sent}</span>
              </li>
              <li className="flex justify-between">
                <span className="text-ghost-400">Drafts pending review</span>
                <span className="text-ghost-200">{analytics.drafts_pending}</span>
              </li>
              <li className="flex justify-between">
                <span className="text-ghost-400">Calls logged</span>
                <span className="text-ghost-200">{analytics.calls_logged}</span>
              </li>
              <li className="flex justify-between">
                <span className="text-ghost-400">Tasks completed</span>
                <span className="text-ghost-200">{analytics.tasks_completed}</span>
              </li>
            </ul>
          </section>
        )}
      </div>
    </div>
  );
}
