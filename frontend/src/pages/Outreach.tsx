import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";

interface Marketplace {
  key: string;
  name: string;
  url: string;
  description: string;
}

interface OutreachResult {
  business: string;
  found: number;
  saved: number;
  emailed: number;
  skipped_no_email: number;
  skipped_no_contact?: number;
  with_phone?: number;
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
}

export function Outreach() {
  const [business, setBusiness] = useState("Refurbished Electronics");
  const [minScore, setMinScore] = useState(50);
  const [autoSend, setAutoSend] = useState(true);
  const [maxLeads, setMaxLeads] = useState(30);
  const [running, setRunning] = useState(false);
  const [result, setResult] = useState<OutreachResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [marketplaces, setMarketplaces] = useState<Marketplace[]>([]);

  useEffect(() => {
    api.outreach.marketplaces().then((r) => setMarketplaces(r.marketplaces));
  }, []);

  const run = async () => {
    setRunning(true);
    setError(null);
    setResult(null);
    try {
      const data = await api.outreach.runWire({
        business,
        auto_send: autoSend,
        min_score: minScore,
        max_leads: maxLeads,
      });
      setResult(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Pipeline failed");
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="p-8 max-w-4xl">
      <header className="mb-8">
        <h2 className="text-2xl font-semibold text-white">Wire lead outreach</h2>
        <p className="text-ghost-400 mt-1 max-w-2xl">
          Finds leads from all Wire marketplaces below, scores highest-first, and
          sends personalized emails or flags phone leads for calling.
        </p>
      </header>

      {marketplaces.length > 0 && (
        <section className="rounded-xl border border-ghost-800 bg-ghost-900/40 p-5 mb-6">
          <h3 className="text-sm font-medium text-white mb-3">Active marketplaces</h3>
          <div className="grid sm:grid-cols-2 gap-3">
            {marketplaces.map((m) => (
              <a
                key={m.key}
                href={m.url}
                target="_blank"
                rel="noreferrer"
                className="p-3 rounded-lg bg-ghost-800/80 hover:bg-ghost-800 transition-colors"
              >
                <p className="font-medium text-ghost-200 text-sm">{m.name}</p>
                <p className="text-xs text-ghost-500 mt-1">{m.description}</p>
              </a>
            ))}
          </div>
        </section>
      )}

      <section className="rounded-xl border border-ghost-800 bg-ghost-900/40 p-6 space-y-4 mb-8">
        <div>
          <label className="block text-sm text-ghost-400 mb-1">Business</label>
          <input
            value={business}
            onChange={(e) => setBusiness(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-ghost-800 border border-ghost-700"
          />
        </div>
        <div className="grid sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm text-ghost-400 mb-1">
              Minimum score ({minScore})
            </label>
            <input
              type="range"
              min={0}
              max={100}
              value={minScore}
              onChange={(e) => setMinScore(Number(e.target.value))}
              className="w-full"
            />
          </div>
          <div>
            <label className="block text-sm text-ghost-400 mb-1">Max leads</label>
            <input
              type="number"
              min={1}
              max={100}
              value={maxLeads}
              onChange={(e) => setMaxLeads(Number(e.target.value))}
              className="w-full px-3 py-2 rounded-lg bg-ghost-800 border border-ghost-700"
            />
          </div>
        </div>
        <label className="flex items-center gap-2 text-sm text-ghost-300 cursor-pointer">
          <input
            type="checkbox"
            checked={autoSend}
            onChange={(e) => setAutoSend(e.target.checked)}
          />
          Auto-send emails via Gmail (highest score first)
        </label>
        <p className="text-xs text-ghost-500">
          IndiaMART suppliers include phone numbers. Leads with phone but no email are
          marked ready to call. Gmail must be connected for auto-send.
        </p>
        <button
          type="button"
          onClick={run}
          disabled={running || !business.trim()}
          className="px-6 py-2.5 rounded-lg bg-accent text-white font-medium hover:bg-accent-hover disabled:opacity-50"
        >
          {running ? "Running pipeline… (about 1–2 min)" : "Generate, score & send"}
        </button>
      </section>

      {error && (
        <div className="mb-6 p-4 rounded-lg bg-red-500/10 border border-red-500/30 text-red-300 text-sm">
          {error}
        </div>
      )}

      {result && (
        <section className="space-y-4">
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <Stat label="Found" value={result.found} />
            <Stat label="Saved" value={result.saved} />
            <Stat label="Emailed" value={result.emailed} />
            <Stat label="With phone" value={result.with_phone ?? 0} />
            <Stat label="No contact" value={result.skipped_no_contact ?? result.skipped_no_email} />
          </div>
          <p className="text-sm text-ghost-400">
            Below min score: {result.below_min_score} ·{" "}
            <Link to="/leads" className="text-accent hover:underline">
              View all leads →
            </Link>
          </p>
          <div className="rounded-xl border border-ghost-800 overflow-hidden">
            <table className="w-full text-sm">
              <thead className="bg-ghost-900 text-ghost-400 text-left">
                <tr>
                  <th className="px-4 py-2">Score</th>
                  <th className="px-4 py-2">Source</th>
                  <th className="px-4 py-2">Lead</th>
                  <th className="px-4 py-2">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-ghost-800">
                {result.leads.map((l) => (
                  <tr key={l.id} className="hover:bg-ghost-900/50">
                    <td className="px-4 py-2 font-semibold text-accent">{l.score}</td>
                    <td className="px-4 py-2 text-ghost-400">{l.source}</td>
                    <td className="px-4 py-2">
                      <Link to={`/leads/${l.id}`} className="text-ghost-200 hover:text-accent">
                        {l.title?.slice(0, 60)}…
                      </Link>
                      {l.email && (
                        <p className="text-xs text-ghost-500">{l.email}</p>
                      )}
                    </td>
                    <td className="px-4 py-2 capitalize text-ghost-400">
                      {l.outreach_status.replace(/_/g, " ")}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}

function Stat({ label, value }: { label: string; value: number }) {
  return (
    <div className="rounded-lg border border-ghost-800 bg-ghost-900/60 p-4">
      <p className="text-xs text-ghost-500 uppercase">{label}</p>
      <p className="text-2xl font-semibold text-white">{value}</p>
    </div>
  );
}
