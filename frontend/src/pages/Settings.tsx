import { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { api } from "../api/client";
import type { GmailStatus } from "../types";

type GmailStatusExtended = GmailStatus & { setup_hint?: string | null };

export function Settings() {
  const [status, setStatus] = useState<GmailStatusExtended | null>(null);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [searchParams] = useSearchParams();

  const load = useCallback(() => {
    setLoading(true);
    setError(null);
    api.gmail
      .status()
      .then((s) => setStatus(s as GmailStatusExtended))
      .catch((e) =>
        setError(
          e instanceof Error
            ? e.message
            : "Cannot reach API. Is the backend running on port 8000?",
        ),
      )
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    load();
    if (searchParams.get("gmail") === "connected") {
      setMessage("Gmail connected successfully.");
    }
  }, [searchParams, load]);

  const connect = async () => {
    if (!status?.configured) {
      setMessage(
        status?.setup_hint ||
          "Add credentials.json to backend/ or set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in backend/.env",
      );
      return;
    }
    setMessage(null);
    try {
      const { auth_url } = await api.gmail.auth();
      window.location.href = auth_url;
    } catch (e) {
      setMessage(e instanceof Error ? e.message : "Failed to start OAuth");
    }
  };

  const sync = async () => {
    setSyncing(true);
    setMessage(null);
    try {
      const result = await api.gmail.sync();
      setMessage(
        `Sync complete: ${result.created} new, ${result.updated} updated.`,
      );
    } catch (e) {
      setMessage(e instanceof Error ? e.message : "Sync failed");
    } finally {
      setSyncing(false);
    }
  };

  const configured = status?.configured ?? false;
  const authenticated = status?.authenticated ?? false;
  const redirectUri =
    status?.redirect_uri || "http://localhost:8000/api/gmail/callback";

  const copyRedirectUri = () => {
    navigator.clipboard.writeText(redirectUri);
    setMessage(`Copied redirect URI: ${redirectUri}`);
  };

  return (
    <div className="p-8 max-w-2xl">
      <header className="mb-8">
        <h2 className="text-2xl font-semibold text-white">Settings</h2>
        <p className="text-ghost-400 mt-1">Gmail integration & sync</p>
      </header>

      {error && (
        <div className="mb-6 p-4 rounded-lg bg-red-500/10 border border-red-500/30 text-red-300 text-sm">
          <p className="font-medium">Backend connection error</p>
          <p className="mt-1">{error}</p>
          <p className="mt-2 text-red-400/80">
            Run: <code className="font-mono">cd backend && uvicorn main:app --reload --port 8000</code>
          </p>
          <button
            type="button"
            onClick={load}
            className="mt-3 px-3 py-1.5 text-xs rounded bg-red-500/20 hover:bg-red-500/30"
          >
            Retry
          </button>
        </div>
      )}

      {message && (
        <div className="mb-6 p-4 rounded-lg bg-ghost-800 text-sm text-ghost-300">
          {message}
        </div>
      )}

      <section className="rounded-xl border border-ghost-800 bg-ghost-900/40 p-6 space-y-4">
        <h3 className="font-medium text-white">Gmail</h3>
        <p className="text-sm text-ghost-400">
          Connect Gmail to import leads from the{" "}
          <code className="text-accent font-mono text-xs">
            {status?.leads_label || "Leads"}
          </code>{" "}
          label.
        </p>

        {loading ? (
          <p className="text-sm text-ghost-500">Checking Gmail status…</p>
        ) : (
          <div className="flex flex-wrap gap-3">
            <span
              className={`inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs ${
                authenticated
                  ? "bg-emerald-500/20 text-emerald-300"
                  : "bg-ghost-700 text-ghost-400"
              }`}
            >
              <span
                className={`w-2 h-2 rounded-full ${
                  authenticated ? "bg-emerald-400" : "bg-ghost-500"
                }`}
              />
              {authenticated ? "Connected" : "Not connected"}
            </span>
            <span
              className={`inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs ${
                configured
                  ? "bg-blue-500/20 text-blue-300"
                  : "bg-amber-500/20 text-amber-300"
              }`}
            >
              {configured ? "OAuth configured" : "OAuth not configured"}
            </span>
          </div>
        )}

        {!loading && !configured && (
          <div className="p-4 rounded-lg bg-amber-500/10 border border-amber-500/30 text-sm text-amber-200/90">
            <p className="font-medium mb-2">Setup required before connecting</p>
            <p className="text-amber-200/70 mb-2">Choose one option:</p>
            <ol className="list-decimal list-inside space-y-1 text-amber-200/80">
              <li>
                Download OAuth JSON from Google Cloud → save as{" "}
                <code className="font-mono text-xs">backend/credentials.json</code>
              </li>
              <li>
                Or add to <code className="font-mono text-xs">backend/.env</code>:
                <pre className="mt-2 p-2 rounded bg-ghost-950 text-xs font-mono overflow-x-auto">
{`GOOGLE_CLIENT_ID=your-client-id
GOOGLE_CLIENT_SECRET=your-client-secret`}
                </pre>
              </li>
            </ol>
          </div>
        )}

        {!loading && configured && (
          <div className="p-4 rounded-lg bg-blue-500/10 border border-blue-500/30 text-sm">
            <p className="font-medium text-blue-200 mb-2">
              Fix &quot;redirect_uri_mismatch&quot; in Google Cloud
            </p>
            {status?.client_id_hint && (
              <p className="text-blue-200/70 mb-2 text-xs font-mono break-all">
                Client ID: {status.client_id_hint}
              </p>
            )}
            <p className="text-blue-200/70 mb-2">
              OAuth client type:{" "}
              <strong>{status?.oauth_client_type || "env vars"}</strong>
              {status?.oauth_client_type === "installed" && (
                <span className="block mt-1 text-amber-300/90">
                  Desktop clients need this exact redirect URI added manually in
                  Google Cloud Console.
                </span>
              )}
            </p>
            <p className="text-blue-200/70 mb-1">
              Add this <strong>exact</strong> Authorized redirect URI:
            </p>
            <div className="flex flex-wrap items-center gap-2 mt-2">
              <code className="flex-1 min-w-0 p-2 rounded bg-ghost-950 text-xs font-mono text-emerald-300 break-all">
                {redirectUri}
              </code>
              <button
                type="button"
                onClick={copyRedirectUri}
                className="shrink-0 px-3 py-2 text-xs rounded-lg bg-blue-600 text-white hover:bg-blue-500"
              >
                Copy
              </button>
            </div>
            {status?.redirect_uris_in_credentials &&
              status.redirect_uris_in_credentials.length > 0 && (
                <p className="mt-2 text-xs text-blue-200/50">
                  In your credentials.json:{" "}
                  {status.redirect_uris_in_credentials.join(", ")}
                </p>
              )}
            <ol className="mt-3 list-decimal list-inside text-xs text-blue-200/60 space-y-1">
              <li>
                <a
                  href="https://console.cloud.google.com/apis/credentials"
                  target="_blank"
                  rel="noreferrer"
                  className="underline hover:text-blue-100"
                >
                  Google Cloud Credentials
                </a>{" "}
                → your OAuth client → Authorized redirect URIs
              </li>
              <li>Paste the URI above → Save → wait 1–2 min → Connect again</li>
              <li>
                Add your Gmail as a test user on the OAuth consent screen if the
                app is in Testing mode
              </li>
            </ol>
          </div>
        )}

        <ul className="text-sm text-ghost-500 space-y-1 list-disc list-inside">
          <li>Google Cloud → enable Gmail API → OAuth consent screen</li>
          <li>Label inbound lead emails as &quot;Leads&quot; in Gmail</li>
        </ul>

        <div className="flex flex-wrap gap-3 pt-2">
          <button
            type="button"
            onClick={connect}
            disabled={loading}
            className={`px-5 py-2.5 text-sm font-medium rounded-lg transition-colors ${
              configured && !loading
                ? "bg-accent text-white hover:bg-accent-hover cursor-pointer"
                : "bg-ghost-700 text-ghost-200 hover:bg-ghost-600 cursor-pointer border border-ghost-600"
            }`}
          >
            {configured ? "Connect Gmail" : "Connect Gmail (setup required)"}
          </button>
          <button
            type="button"
            onClick={sync}
            disabled={!authenticated || syncing || loading}
            className="px-5 py-2.5 text-sm font-medium rounded-lg bg-ghost-700 text-ghost-200 hover:bg-ghost-600 disabled:opacity-40 disabled:cursor-not-allowed"
          >
            {syncing ? "Syncing…" : "Sync leads now"}
          </button>
        </div>
      </section>
    </div>
  );
}
