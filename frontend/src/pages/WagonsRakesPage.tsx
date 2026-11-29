import { FormEvent, useEffect, useState } from "react";
import { Plus, TrainFront, Wrench } from "lucide-react";
import { apiFetch, ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import { formatDateTime } from "../lib/format";
import type { Rake, Terminal, Wagon } from "../types";
import { ErrorState, LoadingState, PermissionDeniedState } from "../components/StateViews";
import { StatusBadge } from "../components/StatusBadge";

const NEXT_RAKE_STATUS: Record<string, string | null> = {
  FORMING: "LOADED",
  LOADED: "DISPATCHED",
  DISPATCHED: "IN_TRANSIT",
  IN_TRANSIT: "ARRIVED",
  ARRIVED: "UNLOADED",
  UNLOADED: "RELEASED",
  RELEASED: null,
};

export function WagonsRakesPage() {
  const { hasRole } = useAuth();
  if (hasRole("CUSTOMER_VIEWER")) {
    return (
      <PermissionDeniedState detail="Internal wagon inventory and rake marshalling registers are restricted to railway operations staff." />
    );
  }
  return <FleetContent />;
}

function FleetContent() {
  const { hasRole } = useAuth();
  const canOperate = hasRole("ADMIN", "OPERATIONS_CONTROLLER", "YARD_MASTER");

  const [tab, setTab] = useState<"wagons" | "rakes">("wagons");
  const [wagons, setWagons] = useState<Wagon[]>([]);
  const [rakes, setRakes] = useState<Rake[]>([]);
  const [terminals, setTerminals] = useState<Terminal[]>([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const [selectedWagonIds, setSelectedWagonIds] = useState<number[]>([]);
  const [targetRakeId, setTargetRakeId] = useState("");

  const [newWagon, setNewWagon] = useState({
    wagon_number: "",
    wagon_type: "BOXN",
    tare_tonnes: "22.4",
    carrying_capacity_tonnes: "61.6",
    current_terminal_id: "",
  });

  const [newRake, setNewRake] = useState({
    rake_number: "",
    traction_type: "ELECTRIC",
    loco_number: "",
    origin_terminal_id: "",
    destination_terminal_id: "",
    target_wagon_count: "42",
  });

  const loadAll = async () => {
    setLoading(true);
    setError(null);
    try {
      const wUrl = statusFilter ? `/wagons?status=${statusFilter}` : "/wagons";
      const [wList, rList, tList] = await Promise.all([
        apiFetch<Wagon[]>(wUrl),
        apiFetch<Rake[]>("/rakes"),
        apiFetch<Terminal[]>("/terminals"),
      ]);
      setWagons(wList);
      setRakes(rList);
      setTerminals(tList);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Failed to load fleet registers.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadAll();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [statusFilter]);

  const toggleWagonSelection = (id: number) => {
    setSelectedWagonIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const assignSelectedToRake = async () => {
    if (!targetRakeId || selectedWagonIds.length === 0) return;
    setError(null);
    setFeedback(null);
    try {
      await apiFetch(`/rakes/${targetRakeId}/assign-wagons`, {
        method: "POST",
        body: JSON.stringify({ wagon_ids: selectedWagonIds }),
      });
      setFeedback(`Assigned ${selectedWagonIds.length} wagon(s) to selected rake.`);
      setSelectedWagonIds([]);
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Unable to assign wagons.");
    }
  };

  const toggleSickLine = async (w: Wagon) => {
    const next = w.status === "SICK_LINE" ? "AVAILABLE" : "SICK_LINE";
    try {
      await apiFetch(`/wagons/${w.id}/status`, {
        method: "PATCH",
        body: JSON.stringify({
          status: next,
          remarks: next === "SICK_LINE" ? "Marked for TXR inspection" : "Certified fit for service",
        }),
      });
      setFeedback(`Wagon ${w.wagon_number} marked ${next}.`);
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Failed to update wagon status.");
    }
  };

  const advanceRake = async (rake: Rake) => {
    const next = NEXT_RAKE_STATUS[rake.status];
    if (!next) return;
    try {
      await apiFetch(`/rakes/${rake.id}/status`, {
        method: "PATCH",
        body: JSON.stringify({ status: next }),
      });
      setFeedback(`Rake ${rake.rake_number} moved to ${next}.`);
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Failed to advance rake.");
    }
  };

  const handleCreateWagon = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await apiFetch("/wagons", {
        method: "POST",
        body: JSON.stringify({
          wagon_number: newWagon.wagon_number.trim().toUpperCase(),
          wagon_type: newWagon.wagon_type,
          tare_tonnes: Number(newWagon.tare_tonnes),
          carrying_capacity_tonnes: Number(newWagon.carrying_capacity_tonnes),
          current_terminal_id: newWagon.current_terminal_id
            ? Number(newWagon.current_terminal_id)
            : null,
        }),
      });
      setNewWagon({ ...newWagon, wagon_number: "" });
      setFeedback("New wagon added to register.");
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Failed to add wagon.");
    }
  };

  const handleCreateRake = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await apiFetch("/rakes", {
        method: "POST",
        body: JSON.stringify({
          rake_number: newRake.rake_number.trim().toUpperCase(),
          traction_type: newRake.traction_type,
          loco_number: newRake.loco_number || null,
          origin_terminal_id: Number(newRake.origin_terminal_id),
          destination_terminal_id: Number(newRake.destination_terminal_id),
          target_wagon_count: Number(newRake.target_wagon_count),
        }),
      });
      setNewRake({ ...newRake, rake_number: "", loco_number: "" });
      setFeedback("New forming rake registered.");
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Failed to create rake.");
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Wagon & Rake Register</h1>
          <p className="text-sm text-slate-500">
            Track rolling stock availability, TXR sick-line status, rake formation, and dispatches.
          </p>
        </div>
        <div className="inline-flex rounded-lg border border-slate-300 bg-white p-1 text-xs font-semibold">
          <button
            type="button"
            onClick={() => setTab("wagons")}
            className={`rounded-md px-3 py-1.5 ${
              tab === "wagons" ? "bg-sky-700 text-white" : "text-slate-700"
            }`}
          >
            Wagons ({wagons.length})
          </button>
          <button
            type="button"
            onClick={() => setTab("rakes")}
            className={`rounded-md px-3 py-1.5 ${
              tab === "rakes" ? "bg-sky-700 text-white" : "text-slate-700"
            }`}
          >
            Rakes ({rakes.length})
          </button>
        </div>
      </div>

      {feedback && (
        <div className="rounded-lg bg-emerald-50 border border-emerald-200 px-4 py-2.5 text-xs font-medium text-emerald-900">
          {feedback}
        </div>
      )}
      {error && <ErrorState message={error} onRetry={loadAll} />}
      {loading && <LoadingState />}

      {!loading && tab === "wagons" && (
        <div className="space-y-4">
          <div className="rounded-xl border border-slate-200 bg-white p-4 flex flex-wrap items-center justify-between gap-3 text-xs">
            <div className="flex items-center gap-2">
              <span className="font-semibold text-slate-700">Filter Status:</span>
              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="rounded-lg border border-slate-300 px-2.5 py-1.5"
              >
                <option value="">All Wagons</option>
                <option value="AVAILABLE">AVAILABLE</option>
                <option value="ALLOCATED">ALLOCATED</option>
                <option value="LOADING">LOADING</option>
                <option value="IN_TRANSIT">IN TRANSIT</option>
                <option value="UNLOADING">UNLOADING</option>
                <option value="SICK_LINE">SICK LINE</option>
              </select>
            </div>

            {canOperate && (
              <div className="flex flex-wrap items-center gap-2">
                <select
                  value={targetRakeId}
                  onChange={(e) => setTargetRakeId(e.target.value)}
                  className="rounded-lg border border-slate-300 px-2.5 py-1.5"
                >
                  <option value="">Assign selected to forming rake...</option>
                  {rakes
                    .filter((r) => r.status === "FORMING" || r.status === "LOADED")
                    .map((r) => (
                      <option key={r.id} value={r.id}>
                        {r.rake_number} ({r.assigned_wagon_count}/{r.target_wagon_count})
                      </option>
                    ))}
                </select>
                <button
                  type="button"
                  disabled={!targetRakeId || selectedWagonIds.length === 0}
                  onClick={() => void assignSelectedToRake()}
                  className="rounded-lg bg-sky-700 px-3 py-1.5 font-semibold text-white disabled:opacity-50"
                >
                  Assign ({selectedWagonIds.length})
                </button>
              </div>
            )}
          </div>

          {canOperate && (
            <form
              onSubmit={handleCreateWagon}
              className="rounded-xl border border-slate-200 bg-white p-4 grid grid-cols-2 sm:grid-cols-6 gap-2 text-xs items-end"
            >
              <div>
                <label className="block font-semibold text-slate-600 mb-1">Wagon #</label>
                <input
                  required
                  placeholder="DEMO-BOXN-3009"
                  value={newWagon.wagon_number}
                  onChange={(e) => setNewWagon({ ...newWagon, wagon_number: e.target.value })}
                  className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-600 mb-1">Type</label>
                <select
                  value={newWagon.wagon_type}
                  onChange={(e) => setNewWagon({ ...newWagon, wagon_type: e.target.value })}
                  className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5"
                >
                  {["BOXN", "BCN", "BCNA", "BTPN", "BLC", "BRN"].map((t) => (
                    <option key={t} value={t}>
                      {t}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block font-semibold text-slate-600 mb-1">Tare (t)</label>
                <input
                  type="number"
                  step="0.1"
                  required
                  value={newWagon.tare_tonnes}
                  onChange={(e) => setNewWagon({ ...newWagon, tare_tonnes: e.target.value })}
                  className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-600 mb-1">Capacity (t)</label>
                <input
                  type="number"
                  step="0.1"
                  required
                  value={newWagon.carrying_capacity_tonnes}
                  onChange={(e) =>
                    setNewWagon({ ...newWagon, carrying_capacity_tonnes: e.target.value })
                  }
                  className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-600 mb-1">Terminal</label>
                <select
                  value={newWagon.current_terminal_id}
                  onChange={(e) =>
                    setNewWagon({ ...newWagon, current_terminal_id: e.target.value })
                  }
                  className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5"
                >
                  <option value="">Unassigned</option>
                  {terminals.map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.code}
                    </option>
                  ))}
                </select>
              </div>
              <button
                type="submit"
                className="inline-flex items-center justify-center gap-1 rounded-lg bg-slate-900 px-3 py-1.5 font-semibold text-white hover:bg-slate-800"
              >
                <Plus className="h-3.5 w-3.5" /> Add Wagon
              </button>
            </form>
          )}

          <div className="rounded-xl border border-slate-200 bg-white overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-xs">
              <thead className="bg-slate-50 text-slate-600">
                <tr>
                  {canOperate && <th className="px-3 py-3 text-left">Sel</th>}
                  <th className="px-4 py-3 text-left font-semibold">Wagon Number</th>
                  <th className="px-4 py-3 text-left font-semibold">Type</th>
                  <th className="px-4 py-3 text-right font-semibold">Tare / Cap (t)</th>
                  <th className="px-4 py-3 text-left font-semibold">Terminal</th>
                  <th className="px-4 py-3 text-left font-semibold">Status</th>
                  <th className="px-4 py-3 text-left font-semibold">Fitness Until</th>
                  {canOperate && <th className="px-4 py-3 text-right font-semibold">TXR</th>}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {wagons.map((w) => (
                  <tr key={w.id} className="hover:bg-slate-50">
                    {canOperate && (
                      <td className="px-3 py-2.5">
                        <input
                          type="checkbox"
                          disabled={w.status !== "AVAILABLE"}
                          checked={selectedWagonIds.includes(w.id)}
                          onChange={() => toggleWagonSelection(w.id)}
                        />
                      </td>
                    )}
                    <td className="px-4 py-2.5 font-mono font-bold text-slate-900">
                      {w.wagon_number}
                    </td>
                    <td className="px-4 py-2.5">{w.wagon_type}</td>
                    <td className="px-4 py-2.5 text-right">
                      {w.tare_tonnes} / {w.carrying_capacity_tonnes}
                    </td>
                    <td className="px-4 py-2.5">{w.current_terminal?.code || "—"}</td>
                    <td className="px-4 py-2.5">
                      <StatusBadge value={w.status} />
                    </td>
                    <td className="px-4 py-2.5 text-slate-500">{w.fitness_valid_until || "—"}</td>
                    {canOperate && (
                      <td className="px-4 py-2.5 text-right">
                        <button
                          type="button"
                          onClick={() => void toggleSickLine(w)}
                          className="inline-flex items-center gap-1 rounded border border-slate-300 px-2 py-1 text-[11px] font-semibold text-slate-700 hover:bg-slate-100"
                        >
                          <Wrench className="h-3 w-3" />
                          {w.status === "SICK_LINE" ? "Certify Fit" : "Sick Line"}
                        </button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {!loading && tab === "rakes" && (
        <div className="space-y-4">
          {canOperate && (
            <form
              onSubmit={handleCreateRake}
              className="rounded-xl border border-slate-200 bg-white p-4 grid grid-cols-2 sm:grid-cols-6 gap-2 text-xs items-end"
            >
              <div>
                <label className="block font-semibold text-slate-600 mb-1">Rake #</label>
                <input
                  required
                  placeholder="RK-DEMO-2609"
                  value={newRake.rake_number}
                  onChange={(e) => setNewRake({ ...newRake, rake_number: e.target.value })}
                  className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-600 mb-1">Traction</label>
                <select
                  value={newRake.traction_type}
                  onChange={(e) => setNewRake({ ...newRake, traction_type: e.target.value })}
                  className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5"
                >
                  <option value="ELECTRIC">ELECTRIC</option>
                  <option value="DIESEL">DIESEL</option>
                  <option value="UNASSIGNED">UNASSIGNED</option>
                </select>
              </div>
              <div>
                <label className="block font-semibold text-slate-600 mb-1">Loco #</label>
                <input
                  placeholder="WAG9-DEMO-31999"
                  value={newRake.loco_number}
                  onChange={(e) => setNewRake({ ...newRake, loco_number: e.target.value })}
                  className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-600 mb-1">Origin</label>
                <select
                  required
                  value={newRake.origin_terminal_id}
                  onChange={(e) => setNewRake({ ...newRake, origin_terminal_id: e.target.value })}
                  className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5"
                >
                  <option value="">Origin...</option>
                  {terminals.map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.code}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block font-semibold text-slate-600 mb-1">Destination</label>
                <select
                  required
                  value={newRake.destination_terminal_id}
                  onChange={(e) =>
                    setNewRake({ ...newRake, destination_terminal_id: e.target.value })
                  }
                  className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5"
                >
                  <option value="">Destination...</option>
                  {terminals.map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.code}
                    </option>
                  ))}
                </select>
              </div>
              <button
                type="submit"
                className="inline-flex items-center justify-center gap-1 rounded-lg bg-slate-900 px-3 py-1.5 font-semibold text-white hover:bg-slate-800"
              >
                <TrainFront className="h-3.5 w-3.5" /> Form Rake
              </button>
            </form>
          )}

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {rakes.map((r) => {
              const nextState = NEXT_RAKE_STATUS[r.status];
              return (
                <div
                  key={r.id}
                  className="rounded-xl border border-slate-200 bg-white p-4 space-y-2.5 text-xs"
                >
                  <div className="flex items-center justify-between">
                    <div>
                      <span className="font-mono text-sm font-bold text-slate-900">
                        {r.rake_number}
                      </span>
                      <span className="ml-2 text-slate-500">
                        {r.traction_type} {r.loco_number ? `• ${r.loco_number}` : ""}
                      </span>
                    </div>
                    <StatusBadge value={r.status} />
                  </div>
                  <div className="text-slate-700">
                    Corridor:{" "}
                    <strong>
                      {r.origin_terminal?.code} &rarr; {r.destination_terminal?.code}
                    </strong>{" "}
                    (Current: {r.current_terminal?.code || "In Section"})
                  </div>
                  <div className="flex flex-wrap items-center justify-between gap-2 text-slate-500">
                    <span>
                      Wagons attached: <strong>{r.assigned_wagon_count}</strong> /{" "}
                      {r.target_wagon_count} target
                    </span>
                    <span>ETA: {formatDateTime(r.eta)}</span>
                  </div>
                  {canOperate && nextState && (
                    <div className="pt-1">
                      <button
                        type="button"
                        onClick={() => void advanceRake(r)}
                        className="rounded-lg bg-sky-700 px-3 py-1.5 font-semibold text-white hover:bg-sky-800"
                      >
                        Advance Rake &rarr; {nextState}
                      </button>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
