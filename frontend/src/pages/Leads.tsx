import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";
import type { Lead } from "../types";

export function Leads() {
  const [leads, setLeads] = useState<Lead[]>([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState("");
  const [phoneOnly, setPhoneOnly] = useState(false);
  const [emailOnly, setEmailOnly] = useState(false);
  const [loading, setLoading] = useState(true);

  const load = () => {
    setLoading(true);
    api.leads
      .list({
        search: search || undefined,
        has_phone: phoneOnly || undefined,
        has_email: emailOnly || undefined,
      })
      .then((r) => {
        setLeads(r.items);
        setTotal(r.total);
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [search, phoneOnly, emailOnly]);

  return (
    <div className="p-8 max-w-5xl">
      <header className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h2 className="text-2xl font-semibold text-white">Leads</h2>
          <p className="text-ghost-400 text-sm mt-1">{total} inbound contacts</p>
        </div>
        <div className="flex gap-2">
          <input
            type="search"
            placeholder="Search name, email, company…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="px-3 py-2 rounded-lg bg-ghost-800 border border-ghost-700 text-sm text-ghost-200 placeholder:text-ghost-500 w-64"
          />
          <label className="flex items-center gap-2 px-3 py-2 rounded-lg bg-ghost-800 border border-ghost-700 text-sm text-ghost-400 cursor-pointer">
            <input
              type="checkbox"
              checked={emailOnly}
              onChange={(e) => setEmailOnly(e.target.checked)}
              className="rounded"
            />
            Email found
          </label>
          <label className="flex items-center gap-2 px-3 py-2 rounded-lg bg-ghost-800 border border-ghost-700 text-sm text-ghost-400 cursor-pointer">
            <input
              type="checkbox"
              checked={phoneOnly}
              onChange={(e) => setPhoneOnly(e.target.checked)}
              className="rounded"
            />
            Has phone
          </label>
        </div>
      </header>

      {loading ? (
        <p className="text-ghost-500">Loading…</p>
      ) : leads.length === 0 ? (
        <p className="text-ghost-500">No leads found.</p>
      ) : (
        <div className="rounded-xl border border-ghost-800 overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-ghost-900 text-ghost-400 text-left">
              <tr>
                <th className="px-4 py-3 font-medium">Score</th>
                <th className="px-4 py-3 font-medium">Contact</th>
                <th className="px-4 py-3 font-medium">Subject</th>
                <th className="px-4 py-3 font-medium">Phone</th>
                <th className="px-4 py-3 font-medium">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-ghost-800">
              {leads.map((lead) => (
                <tr key={lead.id} className="hover:bg-ghost-900/60">
                  <td className="px-4 py-3 font-semibold text-accent">
                    {lead.score ?? 0}
                  </td>
                  <td className="px-4 py-3">
                    <Link
                      to={`/leads/${lead.id}`}
                      className="font-medium text-ghost-200 hover:text-accent"
                    >
                      {lead.sender_name}
                    </Link>
                    {lead.is_test_lead && (
                      <span className="ml-1 text-[10px] text-violet-400">Demo</span>
                    )}
                    {lead.lead_origin === "wire" && (
                      <span className="ml-1 text-[10px] text-ghost-500">Wire</span>
                    )}
                    <p className="text-xs text-ghost-500">{lead.email}</p>
                  </td>
                  <td className="px-4 py-3 text-ghost-400 max-w-xs truncate">
                    {lead.subject}
                  </td>
                  <td className="px-4 py-3 font-mono text-xs text-ghost-400">
                    {lead.phone || "—"}
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge status={lead.status} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
