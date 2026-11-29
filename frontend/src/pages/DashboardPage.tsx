import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  AlertOctagon,
  CheckCircle2,
  Package,
  Radio,
  TrainFront,
  Truck,
} from "lucide-react";
import { apiFetch, ApiError } from "../lib/api";
import { formatDateTime } from "../lib/format";
import type { DashboardSummary, OperationalEvent, Terminal } from "../types";
import { ErrorState, LoadingState } from "../components/StateViews";
import { StatusBadge } from "../components/StatusBadge";

export function DashboardPage() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [events, setEvents] = useState<OperationalEvent[]>([]);
  const [terminals, setTerminals] = useState<Terminal[]>([]);
  const [mockTelemetry, setMockTelemetry] = useState<{
    rake_number: string;
    reported_station_code: string;
    speed_kmph: number;
    disclaimer: string;
  } | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [sum, evs, terms] = await Promise.all([
        apiFetch<DashboardSummary>("/dashboard/summary"),
        apiFetch<OperationalEvent[]>("/dashboard/recent-events?limit=8"),
        apiFetch<Terminal[]>("/terminals"),
      ]);
      setSummary(sum);
      setEvents(evs);
      setTerminals(terms);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Failed to load dashboard.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadData();
  }, []);

  const pollMockAdapter = async () => {
    try {
      const snap = await apiFetch<{
        rake_number: string;
        reported_station_code: string;
        speed_kmph: number;
        disclaimer: string;
      }>("/telemetry/mock-rake/RK-DEMO-2601");
      setMockTelemetry(snap);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Telemetry adapter check failed.");
    }
  };

  if (loading) return <LoadingState message="Loading freight control summary..." />;
  if (error || !summary) return <ErrorState message={error || "Missing summary"} onRetry={loadData} />;

  const kpis = [
    {
      label: "Active Consignments",
      value: summary.active_consignments,
      sub: `${summary.total_consignments} total bookings`,
      icon: Package,
      tone: "text-sky-700 bg-sky-50",
    },
    {
      label: "Active Freight Tonnage",
      value: `${summary.total_tonnage_active.toLocaleString("en-IN")} t`,
      sub: `${summary.delivered_consignments} delivered`,
      icon: Truck,
      tone: "text-emerald-700 bg-emerald-50",
    },
    {
      label: "Rakes in Transit",
      value: summary.rakes_in_transit,
      sub: `${summary.rakes_forming_or_loading} forming / loaded`,
      icon: TrainFront,
      tone: "text-indigo-700 bg-indigo-50",
    },
    {
      label: "Detained Consignments",
      value: summary.detained_consignments,
      sub: `On-time rate: ${summary.on_time_rate_pct}%`,
      icon: AlertOctagon,
      tone: summary.detained_consignments > 0 ? "text-rose-700 bg-rose-50" : "text-slate-700 bg-slate-100",
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Freight Operations Control Dashboard</h1>
          <p className="text-sm text-slate-500">
            Real-time prototype view of rakes, wagons, terminal occupancy, and consignment milestones.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => void pollMockAdapter()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <Radio className="h-3.5 w-3.5 text-sky-600" />
            Test Mock FOIS Adapter
          </button>
          <Link
            to="/consignments"
            className="inline-flex items-center gap-1.5 rounded-lg bg-sky-700 px-3.5 py-2 text-xs font-semibold text-white hover:bg-sky-800"
          >
            Search & Book Consignments
          </Link>
        </div>
      </div>

      {mockTelemetry && (
        <div className="rounded-xl border border-sky-200 bg-sky-50 px-4 py-3 text-xs text-sky-950 flex flex-wrap items-center justify-between gap-2">
          <div>
            <strong>Mock Adapter Response ({mockTelemetry.rake_number}):</strong> Last synthetic
            checkpoint <span className="font-semibold">{mockTelemetry.reported_station_code}</span> at{" "}
            {mockTelemetry.speed_kmph} km/h — {mockTelemetry.disclaimer}
          </div>
          <button
            type="button"
            onClick={() => setMockTelemetry(null)}
            className="text-sky-800 font-semibold hover:underline"
          >
            Dismiss
          </button>
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        {kpis.map((k) => {
          const Icon = k.icon;
          return (
            <div
              key={k.label}
              className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs flex items-start justify-between"
            >
              <div>
                <p className="text-xs font-medium text-slate-500">{k.label}</p>
                <p className="mt-1 text-2xl font-bold text-slate-900">{k.value}</p>
                <p className="mt-1 text-xs text-slate-500">{k.sub}</p>
              </div>
              <div className={`rounded-lg p-2.5 ${k.tone}`}>
                <Icon className="h-5 w-5" />
              </div>
            </div>
          );
        })}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 rounded-xl border border-slate-200 bg-white overflow-hidden">
          <div className="px-4 py-3 border-b border-slate-200 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900">Terminal Workload Snapshot</h2>
            <Link to="/terminals" className="text-xs font-semibold text-sky-700 hover:underline">
              View Map & All Terminals
            </Link>
          </div>
          <div className="divide-y divide-slate-100">
            {terminals.map((t) => {
              const util = t.utilization_pct ?? 0;
              return (
                <div key={t.id} className="px-4 py-3 flex items-center justify-between gap-4">
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs font-bold text-slate-900">{t.code}</span>
                      <span className="text-xs text-slate-600 truncate">{t.name}</span>
                    </div>
                    <div className="text-[11px] text-slate-500 mt-0.5">
                      {t.zone_code}/{t.division_code} • Avail Wagons: {t.available_wagons_count ?? 0} •
                      Sick: {t.sick_wagons_count ?? 0}
                    </div>
                  </div>
                  <div className="w-36 shrink-0">
                    <div className="flex justify-between text-[11px] font-medium text-slate-600 mb-1">
                      <span>
                        {t.active_rakes_count ?? 0}/{t.capacity_rakes} rakes
                      </span>
                      <span>{util}%</span>
                    </div>
                    <div className="h-2 rounded-full bg-slate-100 overflow-hidden">
                      <div
                        className={`h-full rounded-full ${
                          util >= 80
                            ? "bg-rose-600"
                            : util >= 50
                              ? "bg-amber-500"
                              : "bg-sky-600"
                        }`}
                        style={{ width: `${util}%` }}
                      />
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        <div className="lg:col-span-5 rounded-xl border border-slate-200 bg-white overflow-hidden">
          <div className="px-4 py-3 border-b border-slate-200 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Activity className="h-4 w-4 text-sky-700" />
              <h2 className="text-sm font-semibold text-slate-900">Recent Operational Events</h2>
            </div>
            <span className="text-[11px] text-slate-500">Latest {events.length}</span>
          </div>
          <div className="divide-y divide-slate-100 max-h-96 overflow-y-auto">
            {events.map((ev) => (
              <div key={ev.id} className="px-4 py-3 text-xs">
                <div className="flex items-center justify-between gap-2 mb-1">
                  <StatusBadge value={ev.event_type} />
                  <span className="text-[11px] text-slate-400">{formatDateTime(ev.occurred_at)}</span>
                </div>
                <p className="text-slate-700">{ev.remarks || "Operational milestone logged"}</p>
                {ev.delay_reason_code && (
                  <p className="mt-1 text-[11px] font-medium text-rose-700">
                    Delay: {ev.delay_reason_code} ({ev.delay_minutes} min)
                  </p>
                )}
              </div>
            ))}
            {events.length === 0 && (
              <div className="p-6 text-center text-xs text-slate-500">
                <CheckCircle2 className="h-6 w-6 text-slate-300 mx-auto mb-1" />
                No operational events recorded yet.
              </div>
            )}
          </div>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 flex flex-wrap items-center justify-between gap-3 text-xs text-slate-600 dark:text-slate-300">
        <span>
          Fleet Readiness: <strong>{summary.wagons_available}</strong> available wagons •{" "}
          <strong className="text-rose-700">{summary.wagons_sick_line}</strong> in TXR sick-line
        </span>
        <div className="flex flex-wrap items-center gap-3 font-semibold text-sky-700 dark:text-sky-400">
          <Link to="/locomotives" className="hover:underline">
            Locomotives &rarr;
          </Link>
          <Link to="/rake-builder" className="hover:underline">
            Rake Formation Builder &rarr;
          </Link>
          <Link to="/dfc-network" className="hover:underline">
            WDFC & EDFC Maps &rarr;
          </Link>
          <Link to="/tracking" className="hover:underline">
            Live Dispatcher &rarr;
          </Link>
        </div>
      </div>
    </div>
  );
}
