import { useEffect, useState } from "react";
import { ArrowRightLeft, Gauge, Radio, TrainFront } from "lucide-react";
import { apiFetch, ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import { formatDateTime } from "../lib/format";
import type { DfcStation, FreightTrain } from "../types";
import { ErrorState, LoadingState } from "../components/StateViews";
import { StatusBadge } from "../components/StatusBadge";

export function LiveDispatcherPage({ schedulingView = false }: { schedulingView?: boolean }) {
  const { hasRole } = useAuth();
  const canDispatch = hasRole("ADMIN", "OPERATIONS_CONTROLLER", "YARD_MASTER");

  const [trains, setTrains] = useState<FreightTrain[]>([]);
  const [stations, setStations] = useState<DfcStation[]>([]);
  const [corridorFilter, setCorridorFilter] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [selectedTrain, setSelectedTrain] = useState<FreightTrain | null>(null);

  const [dispatchAction, setDispatchAction] = useState("ADVANCE_SECTION");
  const [dispatchStationId, setDispatchStationId] = useState("");
  const [speedKmph, setSpeedKmph] = useState("72");
  const [delayMin, setDelayMin] = useState("0");
  const [notes, setNotes] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      if (corridorFilter) params.set("corridor_code", corridorFilter);
      if (categoryFilter) params.set("freight_category", categoryFilter);
      const [tList, sList] = await Promise.all([
        apiFetch<FreightTrain[]>(`/freight-trains?${params.toString()}`),
        apiFetch<DfcStation[]>("/dfc/stations"),
      ]);
      setTrains(tList);
      setStations(sList);
      if (tList.length > 0 && !selectedTrain) {
        setSelectedTrain(tList[0]);
      } else if (selectedTrain) {
        const refreshed = tList.find((x) => x.id === selectedTrain.id) || tList[0] || null;
        setSelectedTrain(refreshed);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Failed to load freight trains.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [corridorFilter, categoryFilter]);

  const executeDispatch = async () => {
    if (!selectedTrain) return;
    setError(null);
    setMsg(null);
    try {
      const updated = await apiFetch<FreightTrain>(`/freight-trains/${selectedTrain.id}/dispatch`, {
        method: "POST",
        body: JSON.stringify({
          action: dispatchAction,
          station_id: dispatchStationId ? Number(dispatchStationId) : null,
          speed_kmph: Number(speedKmph) || 0,
          delay_minutes: Number(delayMin) || 0,
          notes: notes || null,
        }),
      });
      setSelectedTrain(updated);
      setMsg(`Executed ${dispatchAction} on ${updated.train_number} -> ${updated.status}.`);
      setNotes("");
      setDelayMin("0");
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Dispatch action failed.");
    }
  };

  if (loading) return <LoadingState message="Loading freight train dispatcher & timetable..." />;

  const categories = Array.from(new Set(trains.map((t) => t.freight_category)));

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900 dark:text-white">
            {schedulingView
              ? "Freight Scheduling & Timetable"
              : "Live Freight Train Dispatcher & Crossing Control"}
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Manage train departures, loop-line entries, crossings, overtaking, DFCCIL–IR interchanges,
            and simulated operational tracking.
          </p>
        </div>
        <span className="inline-flex items-center gap-1.5 rounded-lg bg-amber-100 border border-amber-300 px-3 py-1.5 text-xs font-bold text-amber-950">
          <Radio className="h-3.5 w-3.5 text-amber-700" />
          SIMULATION MODE (NO LIVE FOIS FEED)
        </span>
      </div>

      {msg && (
        <div className="rounded-lg bg-emerald-50 border border-emerald-200 px-4 py-2.5 text-xs text-emerald-900">
          {msg}
        </div>
      )}
      {error && <ErrorState message={error} onRetry={loadData} />}

      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-3 flex flex-wrap gap-3 text-xs">
        <select
          value={corridorFilter}
          onChange={(e) => setCorridorFilter(e.target.value)}
          className="rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 px-3 py-1.5"
        >
          <option value="">All Corridors (WDFC, EDFC, IR)</option>
          <option value="WDFC">Western DFC</option>
          <option value="EDFC">Eastern DFC</option>
          <option value="CONVENTIONAL">Conventional IR</option>
        </select>

        <select
          value={categoryFilter}
          onChange={(e) => setCategoryFilter(e.target.value)}
          className="rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 px-3 py-1.5"
        >
          <option value="">All Commodity Categories</option>
          {categories.map((cat) => (
            <option key={cat} value={cat}>
              {cat}
            </option>
          ))}
        </select>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-7 space-y-3">
          {trains.map((t) => {
            const pct = Math.min(
              100,
              Math.round((t.distance_travelled_km / Math.max(t.total_distance_km, 1)) * 100)
            );
            const isSelected = selectedTrain?.id === t.id;
            return (
              <div
                key={t.id}
                onClick={() => setSelectedTrain(t)}
                className={`cursor-pointer rounded-xl border p-4 space-y-2.5 text-xs transition-colors ${
                  isSelected
                    ? "border-sky-600 bg-sky-50/40 dark:bg-sky-950/30"
                    : "border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 hover:border-slate-300"
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <span className="font-mono text-sm font-bold text-slate-900 dark:text-white">
                      {t.train_number}
                    </span>
                    <span className="ml-2 font-semibold text-slate-600 dark:text-slate-300">
                      {t.train_name}
                    </span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <span className="rounded bg-slate-100 dark:bg-slate-800 px-2 py-0.5 text-[10px] font-bold">
                      {t.corridor?.code}
                    </span>
                    <StatusBadge value={t.status} />
                  </div>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-[11px] text-slate-600 dark:text-slate-400">
                  <div>
                    <TrainFront className="inline h-3.5 w-3.5 mr-1 text-sky-700" />
                    Loco: <strong>{t.lead_locomotive?.loco_number || "Unassigned"}</strong>
                  </div>
                  <div>
                    Stock: <strong>{t.wagon_count} × {t.wagon_type_code}</strong>
                  </div>
                  <div>
                    Gross: <strong>{t.gross_weight_tonnes.toLocaleString()} t</strong>
                  </div>
                  <div>
                    <Gauge className="inline h-3.5 w-3.5 mr-1 text-emerald-700" />
                    Speed: <strong>{t.current_speed_kmph} km/h</strong>
                  </div>
                </div>

                <div>
                  <div className="flex justify-between text-[11px] mb-1">
                    <span>
                      {t.origin_station?.station_code} &rarr;{" "}
                      <strong>{t.current_station?.station_code || "En-route"}</strong> &rarr;{" "}
                      {t.destination_station?.station_code}
                    </span>
                    <span>
                      {t.distance_travelled_km} / {t.total_distance_km} km ({pct}%)
                      {t.delay_minutes > 0 ? ` • +${t.delay_minutes}m delay` : ""}
                    </span>
                  </div>
                  <div className="h-2 rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
                    <div className="h-full bg-sky-600 rounded-full" style={{ width: `${pct}%` }} />
                  </div>
                </div>

                {schedulingView && (
                  <div className="text-[11px] text-slate-500 flex flex-wrap justify-between gap-2 pt-1 border-t border-slate-100 dark:border-slate-800">
                    <span>Scheduled Dep: {formatDateTime(t.scheduled_departure)}</span>
                    <span>ETA: {formatDateTime(t.eta)}</span>
                  </div>
                )}
              </div>
            );
          })}
        </div>

        {/* Dispatcher Control Console */}
        <div className="lg:col-span-5 space-y-4">
          {selectedTrain ? (
            <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-4 text-xs">
              <div>
                <h2 className="text-sm font-bold text-slate-900 dark:text-white">
                  Dispatcher Control: {selectedTrain.train_number}
                </h2>
                <p className="text-[11px] text-slate-500 mt-0.5">
                  {selectedTrain.scheduled_route_note}
                </p>
                {selectedTrain.interchange_handover_note && (
                  <p className="mt-1.5 rounded bg-indigo-50 dark:bg-indigo-950/60 px-2.5 py-1.5 text-[11px] text-indigo-900 dark:text-indigo-200 flex items-center gap-1.5">
                    <ArrowRightLeft className="h-3.5 w-3.5 shrink-0" />
                    {selectedTrain.interchange_handover_note}
                  </p>
                )}
              </div>

              {canDispatch ? (
                <div className="space-y-3 border-t border-slate-100 dark:border-slate-800 pt-3">
                  <div>
                    <label className="block font-semibold mb-1">Control / Crossing Action</label>
                    <select
                      value={dispatchAction}
                      onChange={(e) => setDispatchAction(e.target.value)}
                      className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 px-2.5 py-2"
                    >
                      <option value="START_LOADING">Start Loading</option>
                      <option value="MARK_READY">Mark Ready for Departure</option>
                      <option value="DEPART">Depart Origin</option>
                      <option value="ADVANCE_SECTION">Advance Next Block Section</option>
                      <option value="LOOP_ENTRY">Hold on Loop Line</option>
                      <option value="CROSSING_HOLD">Crossing Hold</option>
                      <option value="OVERTAKE">Clear Overtake / Resume Mainline</option>
                      <option value="INTERCHANGE_HANDOVER">Log DFCCIL &harr; IR Interchange</option>
                      <option value="DETAIN">Record Detention</option>
                      <option value="ARRIVE">Arrive Destination</option>
                      <option value="UNLOAD">Start Unloading</option>
                      <option value="COMPLETE">Complete Freight Service</option>
                    </select>
                  </div>

                  <div className="grid grid-cols-3 gap-2">
                    <div className="col-span-2">
                      <label className="block font-semibold mb-1">Checkpoint Station</label>
                      <select
                        value={dispatchStationId}
                        onChange={(e) => setDispatchStationId(e.target.value)}
                        className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 px-2 py-1.5"
                      >
                        <option value="">Keep current station</option>
                        {stations.map((s) => (
                          <option key={s.id} value={s.id}>
                            {s.station_code} — {s.station_name}
                          </option>
                        ))}
                      </select>
                    </div>
                    <div>
                      <label className="block font-semibold mb-1">Speed (km/h)</label>
                      <input
                        type="number"
                        min={0}
                        max={120}
                        value={speedKmph}
                        onChange={(e) => setSpeedKmph(e.target.value)}
                        className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 px-2 py-1.5"
                      />
                    </div>
                  </div>

                  <div className="grid grid-cols-3 gap-2">
                    <div>
                      <label className="block font-semibold mb-1">Delay (+min)</label>
                      <input
                        type="number"
                        min={0}
                        max={1500}
                        value={delayMin}
                        onChange={(e) => setDelayMin(e.target.value)}
                        className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 px-2 py-1.5"
                      />
                    </div>
                    <div className="col-span-2">
                      <label className="block font-semibold mb-1">Control Order / Remarks</label>
                      <input
                        type="text"
                        placeholder="e.g. Loop 2 clearance for priority rake"
                        value={notes}
                        onChange={(e) => setNotes(e.target.value)}
                        className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 px-2 py-1.5"
                      />
                    </div>
                  </div>

                  <button
                    type="button"
                    onClick={() => void executeDispatch()}
                    className="w-full rounded-lg bg-sky-700 px-4 py-2 font-bold text-white hover:bg-sky-800"
                  >
                    Execute Control Order
                  </button>
                </div>
              ) : (
                <p className="text-slate-500">Read-only view for your role.</p>
              )}

              <div className="border-t border-slate-100 dark:border-slate-800 pt-3">
                <h3 className="font-bold text-slate-800 dark:text-slate-200 mb-2">
                  Movement & Crossing Log
                </h3>
                <div className="space-y-2 max-h-56 overflow-y-auto">
                  {selectedTrain.movements.map((mv) => (
                    <div key={mv.id} className="border-l-2 border-sky-600 pl-2.5 py-0.5">
                      <div className="flex justify-between">
                        <span className="font-bold text-slate-800 dark:text-slate-200">
                          {mv.movement_type}
                        </span>
                        <span className="text-[10px] text-slate-400">
                          {formatDateTime(mv.occurred_at)}
                        </span>
                      </div>
                      <p className="text-slate-600 dark:text-slate-400">{mv.notes}</p>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          ) : null}
        </div>
      </div>
    </div>
  );
}
