import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";
import type { CallLog, EmailDraft, Lead } from "../types";

export function LeadDetail() {
  const { id } = useParams<{ id: string }>();
  const leadId = Number(id);

  const [lead, setLead] = useState<Lead | null>(null);
  const [drafts, setDrafts] = useState<EmailDraft[]>([]);
  const [calls, setCalls] = useState<CallLog[]>([]);
  const [activeDraft, setActiveDraft] = useState<EmailDraft | null>(null);
  const [callScript, setCallScript] = useState<string | null>(null);
  const [callOutcome, setCallOutcome] = useState("connected");
  const [callNotes, setCallNotes] = useState("");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  const load = useCallback(() => {
    if (!leadId) return;
    setLoading(true);
    Promise.all([
      api.leads.get(leadId),
      api.emails.listDrafts(leadId),
      api.calls.list(leadId),
    ])
      .then(([l, d, c]) => {
        setLead(l);
        setDrafts(d);
        setCalls(c);
        if (d[0]) setActiveDraft(d[0]);
      })
      .catch((e) => setMessage(e.message))
      .finally(() => setLoading(false));
  }, [leadId]);

  useEffect(() => {
    load();
  }, [load]);

  const summarize = async () => {
    setBusy(true);
    try {
      const updated = await api.leads.summarize(leadId);
      setLead(updated);
      setMessage("AI summary generated.");
    } catch (e) {
      setMessage(e instanceof Error ? e.message : "Failed");
    } finally {
      setBusy(false);
    }
  };

  const createDraft = async (type: "reply" | "follow_up") => {
    setBusy(true);
    try {
      const draft = await api.emails.createDraft(leadId, type);
      setDrafts((prev) => [draft, ...prev]);
      setActiveDraft(draft);
      setMessage("Draft ready for your review.");
    } catch (e) {
      setMessage(e instanceof Error ? e.message : "Failed");
    } finally {
      setBusy(false);
    }
  };

  const saveDraft = async () => {
    if (!activeDraft) return;
    setBusy(true);
    try {
      const updated = await api.emails.updateDraft(activeDraft.id, {
        subject: activeDraft.subject,
        body: activeDraft.body,
      });
      setActiveDraft(updated);
      setMessage("Draft saved.");
    } catch (e) {
      setMessage(e instanceof Error ? e.message : "Failed");
    } finally {
      setBusy(false);
    }
  };

  const sendDraft = async () => {
    if (!activeDraft) return;
    if (!confirm("Send this email? You are approving outreach to this lead.")) return;
    setBusy(true);
    try {
      const sent = await api.emails.sendDraft(activeDraft.id);
      setActiveDraft(sent);
      setDrafts((prev) => prev.map((d) => (d.id === sent.id ? sent : d)));
      load();
      setMessage("Email sent via Gmail.");
    } catch (e) {
      setMessage(e instanceof Error ? e.message : "Failed");
    } finally {
      setBusy(false);
    }
  };

  const generateScript = async () => {
    setBusy(true);
    try {
      const { script } = await api.calls.script(leadId);
      setCallScript(script);
    } catch (e) {
      setMessage(e instanceof Error ? e.message : "Failed");
    } finally {
      setBusy(false);
    }
  };

  const logCall = async () => {
    setBusy(true);
    try {
      await api.calls.log(leadId, {
        outcome: callOutcome,
        notes: callNotes,
        script: callScript || undefined,
      });
      setCallNotes("");
      load();
      setMessage("Call logged.");
    } catch (e) {
      setMessage(e instanceof Error ? e.message : "Failed");
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <div className="p-8 text-ghost-500">Loading lead…</div>;
  if (!lead) return <div className="p-8 text-red-400">Lead not found.</div>;

  return (
    <div className="p-8 max-w-6xl">
      <Link to="/leads" className="text-sm text-ghost-500 hover:text-ghost-300">
        ← Back to leads
      </Link>

      <header className="mt-4 mb-6 flex flex-wrap items-start justify-between gap-4">
        <div>
          <h2 className="text-2xl font-semibold text-white">{lead.sender_name}</h2>
          <p className="text-ghost-400">{lead.email}</p>
          {lead.company && (
            <p className="text-sm text-ghost-500 mt-1">{lead.company}</p>
          )}
        </div>
        <StatusBadge status={lead.status} />
      </header>

      {message && (
        <div className="mb-4 p-3 rounded-lg bg-ghost-800 text-sm text-ghost-300">
          {message}
        </div>
      )}

      <div className="grid lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          <section className="rounded-xl border border-ghost-800 bg-ghost-900/40 p-5">
            <h3 className="font-medium text-white mb-2">{lead.subject}</h3>
            <pre className="text-sm text-ghost-400 whitespace-pre-wrap font-sans max-h-48 overflow-y-auto">
              {lead.message_body || "No message body."}
            </pre>
          </section>

          <section className="rounded-xl border border-ghost-800 bg-ghost-900/40 p-5">
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-medium text-white">AI email drafts</h3>
              <div className="flex gap-2">
                <button
                  onClick={() => createDraft("reply")}
                  disabled={busy}
                  className="px-3 py-1.5 text-xs rounded-lg bg-accent text-white hover:bg-accent-hover disabled:opacity-50"
                >
                  Draft reply
                </button>
                <button
                  onClick={() => createDraft("follow_up")}
                  disabled={busy}
                  className="px-3 py-1.5 text-xs rounded-lg bg-ghost-700 text-ghost-200 hover:bg-ghost-600 disabled:opacity-50"
                >
                  Follow-up
                </button>
              </div>
            </div>
            <p className="text-xs text-ghost-500 mb-4">
              Review and edit before sending. Nothing is sent without your approval.
            </p>
            {activeDraft ? (
              <div className="space-y-3">
                <input
                  value={activeDraft.subject}
                  onChange={(e) =>
                    setActiveDraft({ ...activeDraft, subject: e.target.value })
                  }
                  className="w-full px-3 py-2 rounded-lg bg-ghost-800 border border-ghost-700 text-sm"
                />
                <textarea
                  value={activeDraft.body}
                  onChange={(e) =>
                    setActiveDraft({ ...activeDraft, body: e.target.value })
                  }
                  rows={10}
                  className="w-full px-3 py-2 rounded-lg bg-ghost-800 border border-ghost-700 text-sm font-sans"
                />
                <div className="flex gap-2">
                  <button
                    onClick={saveDraft}
                    disabled={busy || activeDraft.status === "sent"}
                    className="px-4 py-2 text-sm rounded-lg bg-ghost-700 hover:bg-ghost-600 disabled:opacity-50"
                  >
                    Save edits
                  </button>
                  <button
                    onClick={sendDraft}
                    disabled={busy || activeDraft.status === "sent"}
                    className="px-4 py-2 text-sm rounded-lg bg-success/80 text-white hover:bg-success disabled:opacity-50"
                  >
                    {activeDraft.status === "sent" ? "Sent" : "Approve & send"}
                  </button>
                </div>
              </div>
            ) : (
              <p className="text-sm text-ghost-500">No drafts yet.</p>
            )}
            {drafts.length > 1 && (
              <div className="mt-4 flex flex-wrap gap-2">
                {drafts.map((d) => (
                  <button
                    key={d.id}
                    onClick={() => setActiveDraft(d)}
                    className={`text-xs px-2 py-1 rounded ${
                      activeDraft?.id === d.id
                        ? "bg-accent/30 text-accent-hover"
                        : "bg-ghost-800 text-ghost-400"
                    }`}
                  >
                    {d.draft_type} #{d.id}
                  </button>
                ))}
              </div>
            )}
          </section>

          {lead.phone && (
            <section className="rounded-xl border border-ghost-800 bg-ghost-900/40 p-5">
              <h3 className="font-medium text-white mb-2">Calling workflow</h3>
              <p className="text-sm text-ghost-400 mb-3 font-mono">{lead.phone}</p>
              <p className="text-xs text-ghost-500 mb-4">
                You initiate the call — we do not auto-dial. Use your phone or dialer.
              </p>
              <a
                href={`tel:${lead.phone.replace(/\D/g, "")}`}
                className="inline-block px-4 py-2 mb-4 rounded-lg bg-accent text-white text-sm hover:bg-accent-hover"
              >
                Call lead (opens your phone app)
              </a>
              <div className="flex gap-2 mb-4">
                <button
                  onClick={generateScript}
                  disabled={busy}
                  className="px-3 py-1.5 text-xs rounded-lg bg-ghost-700 hover:bg-ghost-600 disabled:opacity-50"
                >
                  Generate call script
                </button>
              </div>
              {callScript && (
                <pre className="text-sm text-ghost-300 whitespace-pre-wrap bg-ghost-800 p-4 rounded-lg mb-4 max-h-64 overflow-y-auto">
                  {callScript}
                </pre>
              )}
              <div className="grid sm:grid-cols-2 gap-3">
                <select
                  value={callOutcome}
                  onChange={(e) => setCallOutcome(e.target.value)}
                  className="px-3 py-2 rounded-lg bg-ghost-800 border border-ghost-700 text-sm"
                >
                  <option value="connected">Connected</option>
                  <option value="voicemail">Voicemail</option>
                  <option value="no_answer">No answer</option>
                  <option value="callback_scheduled">Callback scheduled</option>
                </select>
                <input
                  placeholder="Call notes"
                  value={callNotes}
                  onChange={(e) => setCallNotes(e.target.value)}
                  className="px-3 py-2 rounded-lg bg-ghost-800 border border-ghost-700 text-sm"
                />
              </div>
              <button
                onClick={logCall}
                disabled={busy}
                className="mt-3 px-4 py-2 text-sm rounded-lg bg-ghost-700 hover:bg-ghost-600 disabled:opacity-50"
              >
                Log call outcome
              </button>
              {calls.length > 0 && (
                <ul className="mt-4 space-y-2 text-xs text-ghost-500">
                  {calls.map((c) => (
                    <li key={c.id}>
                      {new Date(c.called_at).toLocaleString()} — {c.outcome}:{" "}
                      {c.notes || "no notes"}
                    </li>
                  ))}
                </ul>
              )}
            </section>
          )}
        </div>

        <aside className="space-y-4">
          <section className="rounded-xl border border-ghost-800 bg-ghost-900/40 p-5">
            <div className="flex items-center justify-between mb-3">
              <h3 className="font-medium text-white">AI summary</h3>
              <button
                onClick={summarize}
                disabled={busy}
                className="text-xs text-accent hover:text-accent-hover disabled:opacity-50"
              >
                Generate
              </button>
            </div>
            <p className="text-sm text-ghost-400 whitespace-pre-wrap">
              {lead.ai_summary || "No summary yet. Click Generate."}
            </p>
          </section>

          <section className="rounded-xl border border-ghost-800 bg-ghost-900/40 p-5 text-sm space-y-2">
            {lead.score != null && lead.score > 0 && (
              <p>
                <span className="text-ghost-500">Lead score:</span>{" "}
                <strong className="text-accent">{lead.score}</strong>
              </p>
            )}
            {lead.intent_needs && (
              <p>
                <span className="text-ghost-500">Needs:</span> {lead.intent_needs}
              </p>
            )}
            {lead.outreach_status && (
              <p>
                <span className="text-ghost-500">Outreach:</span>{" "}
                {lead.outreach_status.replace(/_/g, " ")}
              </p>
            )}
            {lead.lead_origin === "wire" && !lead.email && (
              <p className="text-amber-400/90 text-xs">
                No email found in post — add one below to enable outreach.
              </p>
            )}
            <p>
              <span className="text-ghost-500">Consent:</span>{" "}
              {lead.consent_confirmed ? "Confirmed (inbound)" : "Wire / outbound"}
            </p>
            {lead.received_at && (
              <p>
                <span className="text-ghost-500">Received:</span>{" "}
                {new Date(lead.received_at).toLocaleString()}
              </p>
            )}
          </section>
        </aside>
      </div>
    </div>
  );
}
