import { FormEvent, useEffect, useState } from "react";
import { apiFetch, ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import { formatDateTime } from "../lib/format";
import type { AuditLog } from "../types";
import { ErrorState, LoadingState, PermissionDeniedState } from "../components/StateViews";

export function AuditLogsPage() {
  const { hasRole } = useAuth();
  if (!hasRole("ADMIN", "AUDITOR")) {
    return (
      <PermissionDeniedState detail="Immutable audit logs are restricted to Admin and Vigilance/Accounts Auditor roles." />
    );
  }
  return <AuditLogsContent />;
}

function AuditLogsContent() {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [actionFilter, setActionFilter] = useState("");
  const [actorFilter, setActorFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadLogs = async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      if (actionFilter.trim()) params.set("action", actionFilter.trim());
      if (actorFilter.trim()) params.set("actor_username", actorFilter.trim());
      const rows = await apiFetch<AuditLog[]>(`/audit-logs?${params.toString()}`);
      setLogs(rows);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Failed to load audit logs.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadLogs();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleFilter = (e: FormEvent) => {
    e.preventDefault();
    void loadLogs();
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Security & Operations Audit Log</h1>
        <p className="text-sm text-slate-500">
          Traceable ledger of logins, permission denials, bookings, status transitions, imports, and
          document events.
        </p>
      </div>

      <form
        onSubmit={handleFilter}
        className="rounded-xl border border-slate-200 bg-white p-4 grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs"
      >
        <input
          type="text"
          placeholder="Filter by action (e.g. PERMISSION_DENIED)"
          value={actionFilter}
          onChange={(e) => setActionFilter(e.target.value)}
          className="rounded-lg border border-slate-300 px-3 py-2"
        />
        <input
          type="text"
          placeholder="Filter by actor username"
          value={actorFilter}
          onChange={(e) => setActorFilter(e.target.value)}
          className="rounded-lg border border-slate-300 px-3 py-2"
        />
        <button
          type="submit"
          className="rounded-lg bg-slate-900 px-4 py-2 font-semibold text-white hover:bg-slate-800"
        >
          Filter Audit Trail
        </button>
      </form>

      {loading && <LoadingState />}
      {error && <ErrorState message={error} onRetry={loadLogs} />}
      {!loading && !error && (
        <div className="rounded-xl border border-slate-200 bg-white overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-xs">
            <thead className="bg-slate-50 text-slate-600">
              <tr>
                <th className="px-4 py-3 text-left font-semibold">Timestamp</th>
                <th className="px-4 py-3 text-left font-semibold">Actor</th>
                <th className="px-4 py-3 text-left font-semibold">Action</th>
                <th className="px-4 py-3 text-left font-semibold">Entity</th>
                <th className="px-4 py-3 text-left font-semibold">Summary</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {logs.map((log) => (
                <tr key={log.id} className="hover:bg-slate-50">
                  <td className="px-4 py-2.5 text-slate-500 whitespace-nowrap">
                    {formatDateTime(log.created_at)}
                  </td>
                  <td className="px-4 py-2.5">
                    <span className="font-semibold text-slate-900">{log.actor_username}</span>
                    <span className="block text-[10px] text-slate-500">{log.actor_role}</span>
                  </td>
                  <td className="px-4 py-2.5 font-mono font-semibold text-sky-800">{log.action}</td>
                  <td className="px-4 py-2.5 text-slate-700">
                    {log.entity_type} ({log.entity_id})
                  </td>
                  <td className="px-4 py-2.5 text-slate-700">{log.summary}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
