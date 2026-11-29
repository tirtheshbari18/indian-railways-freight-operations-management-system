import { FormEvent, useEffect, useState } from "react";
import { Plus } from "lucide-react";
import { apiFetch, ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import type { Consignment, Terminal } from "../types";
import { ErrorState, LoadingState } from "../components/StateViews";
import { TerminalMap } from "../components/TerminalMap";

export function TerminalsPage() {
  const { hasRole } = useAuth();
  const canCreate = hasRole("ADMIN", "OPERATIONS_CONTROLLER");

  const [terminals, setTerminals] = useState<Terminal[]>([]);
  const [consignments, setConsignments] = useState<Consignment[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showAdd, setShowAdd] = useState(false);

  const [form, setForm] = useState({
    code: "",
    name: "",
    terminal_type: "GOODS_SHED",
    zone_code: "CR",
    division_code: "BB",
    state: "Maharashtra",
    capacity_rakes: "6",
    loading_bays: "4",
    latitude: "19.9975",
    longitude: "73.7898",
  });

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [tList, cList] = await Promise.all([
        apiFetch<Terminal[]>("/terminals"),
        apiFetch<Consignment[]>("/consignments"),
      ]);
      setTerminals(tList);
      setConsignments(cList);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Failed to load terminal workload.");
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
    try {
      await apiFetch("/terminals", {
        method: "POST",
        body: JSON.stringify({
          ...form,
          code: form.code.trim().toUpperCase(),
          capacity_rakes: Number(form.capacity_rakes),
          loading_bays: Number(form.loading_bays),
          latitude: Number(form.latitude),
          longitude: Number(form.longitude),
        }),
      });
      setShowAdd(false);
      setForm({ ...form, code: "", name: "" });
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Failed to create terminal.");
    }
  };

  if (loading) return <LoadingState message="Loading terminal capacities and map..." />;
  if (error && terminals.length === 0) return <ErrorState message={error} onRetry={loadData} />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Goods Terminals, Sidings & Corridor Map</h1>
          <p className="text-sm text-slate-500">
            Terminal rake capacity, bay occupancy, and synthetic geographic freight corridors.
          </p>
        </div>
        {canCreate && (
          <button
            type="button"
            onClick={() => setShowAdd(!showAdd)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-sky-700 px-3.5 py-2 text-xs font-semibold text-white hover:bg-sky-800"
          >
            <Plus className="h-4 w-4" />
            {showAdd ? "Close Form" : "Register Demo Terminal"}
          </button>
        )}
      </div>

      {error && <ErrorState message={error} />}

      {showAdd && canCreate && (
        <form
          onSubmit={handleCreate}
          className="rounded-xl border border-slate-200 bg-white p-4 grid grid-cols-2 sm:grid-cols-5 gap-3 text-xs"
        >
          <input
            required
            placeholder="Code (e.g. NK-GS)"
            value={form.code}
            onChange={(e) => setForm({ ...form, code: e.target.value })}
            className="rounded-lg border border-slate-300 px-2.5 py-2"
          />
          <input
            required
            placeholder="Terminal Name (Demo)"
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
            className="rounded-lg border border-slate-300 px-2.5 py-2 sm:col-span-2"
          />
          <select
            value={form.terminal_type}
            onChange={(e) => setForm({ ...form, terminal_type: e.target.value })}
            className="rounded-lg border border-slate-300 px-2.5 py-2"
          >
            <option value="GOODS_SHED">GOODS SHED</option>
            <option value="PRIVATE_SIDING">PRIVATE SIDING</option>
            <option value="ICD">ICD</option>
            <option value="YARD">YARD</option>
          </select>
          <input
            required
            placeholder="State"
            value={form.state}
            onChange={(e) => setForm({ ...form, state: e.target.value })}
            className="rounded-lg border border-slate-300 px-2.5 py-2"
          />
          <input
            required
            placeholder="Zone (e.g. CR)"
            value={form.zone_code}
            onChange={(e) => setForm({ ...form, zone_code: e.target.value })}
            className="rounded-lg border border-slate-300 px-2.5 py-2"
          />
          <input
            required
            placeholder="Division (e.g. BB)"
            value={form.division_code}
            onChange={(e) => setForm({ ...form, division_code: e.target.value })}
            className="rounded-lg border border-slate-300 px-2.5 py-2"
          />
          <input
            type="number"
            required
            placeholder="Latitude"
            step="0.0001"
            value={form.latitude}
            onChange={(e) => setForm({ ...form, latitude: e.target.value })}
            className="rounded-lg border border-slate-300 px-2.5 py-2"
          />
          <input
            type="number"
            required
            placeholder="Longitude"
            step="0.0001"
            value={form.longitude}
            onChange={(e) => setForm({ ...form, longitude: e.target.value })}
            className="rounded-lg border border-slate-300 px-2.5 py-2"
          />
          <button
            type="submit"
            className="rounded-lg bg-slate-900 px-4 py-2 font-semibold text-white hover:bg-slate-800"
          >
            Save Terminal
          </button>
        </form>
      )}

      <TerminalMap terminals={terminals} consignments={consignments} />

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {terminals.map((t) => {
          const util = t.utilization_pct ?? 0;
          return (
            <div key={t.id} className="rounded-xl border border-slate-200 bg-white p-4 space-y-2.5">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <span className="font-mono text-xs font-bold text-sky-700">{t.code}</span>
                  <h3 className="text-sm font-bold text-slate-900">{t.name}</h3>
                </div>
                <span className="rounded bg-slate-100 px-2 py-0.5 text-[10px] font-semibold text-slate-700">
                  {t.terminal_type.replace(/_/g, " ")}
                </span>
              </div>
              <p className="text-xs text-slate-500">
                Zone: {t.zone_code} • Div: {t.division_code} • {t.state}
              </p>
              <div className="grid grid-cols-3 gap-2 text-center bg-slate-50 rounded-lg p-2 text-xs">
                <div>
                  <div className="text-[10px] text-slate-500">Active Rakes</div>
                  <div className="font-bold text-slate-900">
                    {t.active_rakes_count ?? 0}/{t.capacity_rakes}
                  </div>
                </div>
                <div>
                  <div className="text-[10px] text-slate-500">Avail Wagons</div>
                  <div className="font-bold text-emerald-700">{t.available_wagons_count ?? 0}</div>
                </div>
                <div>
                  <div className="text-[10px] text-slate-500">Sick Line</div>
                  <div className="font-bold text-rose-700">{t.sick_wagons_count ?? 0}</div>
                </div>
              </div>
              <div>
                <div className="flex justify-between text-[11px] font-medium text-slate-600 mb-1">
                  <span>Bay Workload ({t.loading_bays} bays)</span>
                  <span>{util}%</span>
                </div>
                <div className="h-2 rounded-full bg-slate-100 overflow-hidden">
                  <div
                    className={`h-full rounded-full ${
                      util >= 80 ? "bg-rose-600" : util >= 50 ? "bg-amber-500" : "bg-sky-600"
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
  );
}
