import { useEffect, useState } from "react";
import { Lock } from "lucide-react";
import { apiFetch, ApiError } from "../lib/api";
import { formatInr } from "../lib/format";
import type { AnalyticsOverview } from "../types";
import { ErrorState, LoadingState } from "../components/StateViews";

export function AnalyticsPage() {
  const [data, setData] = useState<AnalyticsOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAnalytics = async () => {
    setLoading(true);
    setError(null);
    try {
      const resp = await apiFetch<AnalyticsOverview>("/analytics/overview");
      setData(resp);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Failed to load analytics.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadAnalytics();
  }, []);

  if (loading) return <LoadingState message="Computing commodity, route & delay analytics..." />;
  if (error || !data) return <ErrorState message={error || "No analytics"} onRetry={loadAnalytics} />;

  const maxDelayMin = Math.max(...data.delay_breakdown.map((d) => d.total_delay_minutes), 1);
  const maxTonnes = Math.max(...data.commodity_breakdown.map((c) => c.total_tonnes), 1);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Delay Reasons, Commodity & Route Analytics</h1>
          <p className="text-sm text-slate-500">
            Operational bottlenecks, commodity volume share, and corridor performance metrics (Demo).
          </p>
        </div>
        {data.commercial_values_masked && (
          <span className="inline-flex items-center gap-1.5 rounded-lg bg-amber-50 border border-amber-200 px-3 py-1.5 text-xs font-medium text-amber-900">
            <Lock className="h-3.5 w-3.5" /> Freight revenue figures masked for your role
          </span>
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-bold text-slate-900 mb-4">Delay Reasons Breakdown</h2>
          {data.delay_breakdown.length === 0 ? (
            <p className="text-xs text-slate-500">No delay events logged.</p>
          ) : (
            <div className="space-y-3">
              {data.delay_breakdown.map((item) => (
                <div key={item.delay_reason_code}>
                  <div className="flex justify-between text-xs mb-1">
                    <span className="font-medium text-slate-800">{item.label}</span>
                    <span className="font-semibold text-rose-700">
                      {item.total_delay_minutes} min ({item.event_count} events)
                    </span>
                  </div>
                  <div className="h-2.5 rounded-full bg-slate-100 overflow-hidden">
                    <div
                      className="h-full rounded-full bg-rose-600"
                      style={{
                        width: `${Math.round((item.total_delay_minutes / maxDelayMin) * 100)}%`,
                      }}
                    />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-bold text-slate-900 mb-4">Commodity Volume & Tariff Share</h2>
          <div className="space-y-3">
            {data.commodity_breakdown.map((c) => (
              <div key={c.commodity_code}>
                <div className="flex justify-between text-xs mb-1">
                  <span className="font-medium text-slate-800">
                    {c.commodity_name} ({c.consignment_count})
                  </span>
                  <span className="font-semibold text-slate-900">
                    {c.total_tonnes.toLocaleString("en-IN")} t
                    {c.total_freight_inr !== null ? ` • ${formatInr(c.total_freight_inr)}` : ""}
                  </span>
                </div>
                <div className="h-2.5 rounded-full bg-slate-100 overflow-hidden">
                  <div
                    className="h-full rounded-full bg-sky-700"
                    style={{ width: `${Math.round((c.total_tonnes / maxTonnes) * 100)}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white overflow-x-auto">
        <div className="px-5 py-3 border-b border-slate-200">
          <h2 className="text-sm font-bold text-slate-900">Top Origin–Destination Freight Corridors</h2>
        </div>
        <table className="min-w-full divide-y divide-slate-200 text-xs">
          <thead className="bg-slate-50 text-slate-600">
            <tr>
              <th className="px-4 py-3 text-left font-semibold">Corridor</th>
              <th className="px-4 py-3 text-left font-semibold">Terminal Pair</th>
              <th className="px-4 py-3 text-right font-semibold">Consignments</th>
              <th className="px-4 py-3 text-right font-semibold">Total Tonnage</th>
              <th className="px-4 py-3 text-right font-semibold">Avg Delay (min)</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {data.top_routes.map((r) => (
              <tr key={`${r.origin_code}-${r.destination_code}`}>
                <td className="px-4 py-3 font-mono font-bold text-slate-900">
                  {r.origin_code} &rarr; {r.destination_code}
                </td>
                <td className="px-4 py-3 text-slate-600">
                  {r.origin_name} &rarr; {r.destination_name}
                </td>
                <td className="px-4 py-3 text-right font-semibold">{r.consignment_count}</td>
                <td className="px-4 py-3 text-right font-semibold">
                  {r.total_tonnes.toLocaleString("en-IN")} t
                </td>
                <td className="px-4 py-3 text-right text-rose-700 font-semibold">
                  {r.avg_delay_minutes} m
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
