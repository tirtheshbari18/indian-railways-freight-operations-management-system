import { FormEvent, useEffect, useState } from "react";
import { UserPlus } from "lucide-react";
import { apiFetch, ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import type { Party, User, UserRole } from "../types";
import { ErrorState, LoadingState, PermissionDeniedState } from "../components/StateViews";

const ALL_ROLES: UserRole[] = [
  "ADMIN",
  "OPERATIONS_CONTROLLER",
  "YARD_MASTER",
  "COMMERCIAL_CLERK",
  "AUDITOR",
  "CUSTOMER_VIEWER",
];

export function AdminUsersPage() {
  const { hasRole } = useAuth();
  if (!hasRole("ADMIN")) {
    return <PermissionDeniedState detail="User and RBAC administration is restricted to ADMIN." />;
  }
  return <AdminUsersContent />;
}

function AdminUsersContent() {
  const [users, setUsers] = useState<User[]>([]);
  const [parties, setParties] = useState<Party[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);

  const [form, setForm] = useState({
    username: "",
    email: "",
    full_name: "",
    role: "OPERATIONS_CONTROLLER" as UserRole,
    password: "",
    party_id: "",
  });

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [uList, pList] = await Promise.all([
        apiFetch<User[]>("/admin/users"),
        apiFetch<Party[]>("/parties"),
      ]);
      setUsers(uList);
      setParties(pList);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Failed to load users.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadData();
  }, []);

  const handleCreate = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setMsg(null);
    try {
      await apiFetch("/admin/users", {
        method: "POST",
        body: JSON.stringify({
          username: form.username.trim(),
          email: form.email.trim(),
          full_name: form.full_name.trim(),
          role: form.role,
          password: form.password,
          party_id: form.role === "CUSTOMER_VIEWER" && form.party_id ? Number(form.party_id) : null,
        }),
      });
      setForm({
        username: "",
        email: "",
        full_name: "",
        role: "OPERATIONS_CONTROLLER",
        password: "",
        party_id: "",
      });
      setMsg("Created new user account.");
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Failed to create user.");
    }
  };

  const toggleActive = async (u: User) => {
    setError(null);
    try {
      await apiFetch(`/admin/users/${u.id}`, {
        method: "PATCH",
        body: JSON.stringify({ is_active: !u.is_active }),
      });
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Update failed.");
    }
  };

  if (loading) return <LoadingState />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900">User & Role Administration</h1>
        <p className="text-sm text-slate-500">
          Manage system accounts, RBAC roles, and customer party scoping.
        </p>
      </div>

      {msg && (
        <div className="rounded-lg bg-emerald-50 border border-emerald-200 px-4 py-2.5 text-xs text-emerald-900">
          {msg}
        </div>
      )}
      {error && <ErrorState message={error} onRetry={loadData} />}

      <form
        onSubmit={handleCreate}
        className="rounded-xl border border-slate-200 bg-white p-4 grid grid-cols-1 sm:grid-cols-3 lg:grid-cols-6 gap-2.5 text-xs items-end"
      >
        <input
          required
          placeholder="Username"
          value={form.username}
          onChange={(e) => setForm({ ...form, username: e.target.value })}
          className="rounded-lg border border-slate-300 px-2.5 py-2"
        />
        <input
          required
          type="email"
          placeholder="Email"
          value={form.email}
          onChange={(e) => setForm({ ...form, email: e.target.value })}
          className="rounded-lg border border-slate-300 px-2.5 py-2"
        />
        <input
          required
          placeholder="Full Name"
          value={form.full_name}
          onChange={(e) => setForm({ ...form, full_name: e.target.value })}
          className="rounded-lg border border-slate-300 px-2.5 py-2"
        />
        <select
          value={form.role}
          onChange={(e) => setForm({ ...form, role: e.target.value as UserRole })}
          className="rounded-lg border border-slate-300 px-2.5 py-2"
        >
          {ALL_ROLES.map((r) => (
            <option key={r} value={r}>
              {r}
            </option>
          ))}
        </select>
        {form.role === "CUSTOMER_VIEWER" ? (
          <select
            required
            value={form.party_id}
            onChange={(e) => setForm({ ...form, party_id: e.target.value })}
            className="rounded-lg border border-slate-300 px-2.5 py-2"
          >
            <option value="">Link Party...</option>
            {parties.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
        ) : (
          <input
            required
            type="password"
            minLength={8}
            placeholder="Password (8+ chars)"
            value={form.password}
            onChange={(e) => setForm({ ...form, password: e.target.value })}
            className="rounded-lg border border-slate-300 px-2.5 py-2"
          />
        )}
        <button
          type="submit"
          className="inline-flex items-center justify-center gap-1 rounded-lg bg-sky-700 px-3 py-2 font-semibold text-white hover:bg-sky-800"
        >
          <UserPlus className="h-3.5 w-3.5" /> Add User
        </button>
        {form.role === "CUSTOMER_VIEWER" && (
          <input
            required
            type="password"
            minLength={8}
            placeholder="Password (8+ chars)"
            value={form.password}
            onChange={(e) => setForm({ ...form, password: e.target.value })}
            className="rounded-lg border border-slate-300 px-2.5 py-2 sm:col-span-2"
          />
        )}
      </form>

      <div className="rounded-xl border border-slate-200 bg-white overflow-x-auto">
        <table className="min-w-full divide-y divide-slate-200 text-xs">
          <thead className="bg-slate-50 text-slate-600">
            <tr>
              <th className="px-4 py-3 text-left font-semibold">Username</th>
              <th className="px-4 py-3 text-left font-semibold">Full Name</th>
              <th className="px-4 py-3 text-left font-semibold">Role</th>
              <th className="px-4 py-3 text-left font-semibold">Status</th>
              <th className="px-4 py-3 text-right font-semibold">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {users.map((u) => (
              <tr key={u.id}>
                <td className="px-4 py-3 font-mono font-bold text-slate-900">{u.username}</td>
                <td className="px-4 py-3">{u.full_name}</td>
                <td className="px-4 py-3 font-semibold text-sky-800">{u.role}</td>
                <td className="px-4 py-3">
                  <span
                    className={`rounded px-2 py-0.5 text-[11px] font-semibold ${
                      u.is_active ? "bg-emerald-50 text-emerald-800" : "bg-rose-50 text-rose-800"
                    }`}
                  >
                    {u.is_active ? "ACTIVE" : "DISABLED"}
                  </span>
                </td>
                <td className="px-4 py-3 text-right">
                  <button
                    type="button"
                    onClick={() => void toggleActive(u)}
                    className="rounded border border-slate-300 px-2.5 py-1 text-[11px] font-semibold text-slate-700 hover:bg-slate-100"
                  >
                    {u.is_active ? "Deactivate" : "Reactivate"}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
