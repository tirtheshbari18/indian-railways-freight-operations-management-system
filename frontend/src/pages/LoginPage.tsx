import { FormEvent, useEffect, useRef, useState } from "react";
import { AlertTriangle, KeyRound, Loader2, Lock, Shield } from "lucide-react";
import { apiFetch, ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import type { DemoAccountHint } from "../types";

export function LoginPage() {
  const { login, sessionNotice, clearSessionNotice } = useAuth();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const submitLockRef = useRef(false);
  const [error, setError] = useState<string | null>(null);
  const [demoAccounts, setDemoAccounts] = useState<DemoAccountHint[]>([]);
  const [backendOfflineMsg, setBackendOfflineMsg] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<DemoAccountHint[]>("/auth/demo-accounts")
      .then((accounts) => {
        setDemoAccounts(accounts);
        setBackendOfflineMsg(null);
      })
      .catch((err) => {
        setDemoAccounts([]);
        setBackendOfflineMsg(
          err instanceof ApiError ? err.detail : "Authentication service unavailable."
        );
      });
  }, []);

  const executeLogin = async (u: string, p: string) => {
    if (submitLockRef.current) return;
    submitLockRef.current = true;
    setError(null);
    clearSessionNotice();
    setSubmitting(true);
    try {
      await login(u, p);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.detail
          : "Authentication service temporarily unavailable. Please try again."
      );
    } finally {
      submitLockRef.current = false;
      setSubmitting(false);
    }
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!username.trim() || !password) {
      setError("Please enter both username/email and password.");
      return;
    }
    await executeLogin(username.trim(), password);
  };

  const quickLogin = async (acc: DemoAccountHint) => {
    setUsername(acc.username);
    setPassword(acc.demo_password);
    await executeLogin(acc.username, acc.demo_password);
  };

  return (
    <div className="min-h-screen bg-slate-950 flex flex-col justify-center py-8 px-4 sm:px-6 lg:px-8">
      <div className="max-w-5xl w-full mx-auto grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <div className="lg:col-span-5 bg-white rounded-2xl shadow-xl p-6 sm:p-8 border border-slate-200">
          <div className="flex items-center gap-3 mb-6">
            <div className="h-10 w-10 rounded-xl bg-sky-700 text-white flex items-center justify-center font-bold">
              FR
            </div>
            <div>
              <h1 className="text-lg font-bold text-slate-900">
                Freight Operations Management
              </h1>
              <p className="text-xs text-slate-500">
                Indian Railways Domain Prototype (CRIS / RailTel Portfolio)
              </p>
            </div>
          </div>

          <div className="mb-5 rounded-lg bg-amber-50 border border-amber-200 p-3 text-xs text-amber-950 flex items-start gap-2">
            <AlertTriangle className="h-4 w-4 text-amber-600 shrink-0 mt-0.5" />
            <span>
              <strong>Simulated Environment:</strong> All terminals, rakes, wagons, and parties are
              synthetic demo data. Not connected to FOIS or live CRIS systems.
            </span>
          </div>

          {sessionNotice && (
            <div className="mb-4 rounded-lg bg-amber-50 border border-amber-300 px-3 py-2 text-xs font-medium text-amber-900">
              {sessionNotice}
            </div>
          )}

          {backendOfflineMsg && (
            <div className="mb-4 rounded-lg bg-rose-50 border border-rose-200 px-3 py-2 text-xs font-medium text-rose-800">
              {backendOfflineMsg}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Username or Email
              </label>
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="e.g. admin_demo or ctrl_demo"
                disabled={submitting}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-sky-600 focus:outline-none focus:ring-2 focus:ring-sky-600/20 disabled:bg-slate-100"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Password
              </label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                disabled={submitting}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-sky-600 focus:outline-none focus:ring-2 focus:ring-sky-600/20 disabled:bg-slate-100"
                required
              />
            </div>

            {error && (
              <div className="rounded-lg bg-rose-50 border border-rose-200 px-3 py-2 text-xs font-medium text-rose-800">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="w-full flex items-center justify-center gap-2 rounded-lg bg-sky-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-sky-800 disabled:opacity-60"
            >
              {submitting ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Authenticating...
                </>
              ) : (
                <>
                  <Lock className="h-4 w-4" />
                  Sign In to Control Room
                </>
              )}
            </button>
          </form>
        </div>

        <div className="lg:col-span-7 bg-slate-900 rounded-2xl border border-slate-800 p-6 text-slate-100">
          <div className="flex items-center gap-2 mb-2">
            <Shield className="h-5 w-5 text-sky-400" />
            <h2 className="text-base font-semibold">Demo Role Accounts (RBAC Verification)</h2>
          </div>
          <p className="text-xs text-slate-400 mb-4">
            Select any synthetic account below to test role-based permissions, commercial PII
            masking, customer party scoping, and operational workflows.
          </p>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {demoAccounts.map((acc) => (
              <button
                key={acc.username}
                type="button"
                disabled={submitting}
                onClick={() => void quickLogin(acc)}
                className="text-left rounded-xl border border-slate-700 bg-slate-800/70 hover:bg-slate-800 hover:border-sky-500 p-3.5 transition-colors disabled:opacity-60"
              >
                <div className="flex items-center justify-between gap-2 mb-1">
                  <span className="text-xs font-bold text-sky-300">{acc.role}</span>
                  <KeyRound className="h-3.5 w-3.5 text-slate-400" />
                </div>
                <div className="text-sm font-semibold text-white">{acc.username}</div>
                <div className="text-[11px] text-slate-400 mt-1 leading-relaxed">
                  {acc.description}
                </div>
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
