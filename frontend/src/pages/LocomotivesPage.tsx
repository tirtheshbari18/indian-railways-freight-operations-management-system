import { FormEvent, useEffect, useState } from "react";
import { Download, Plus, ShieldAlert, Trash2, Wrench } from "lucide-react";
import { apiDownload, apiFetch, ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import type { Locomotive, LocomotiveClass, Terminal } from "../types";
import { ErrorState, LoadingState } from "../components/StateViews";
import { StatusBadge } from "../components/StatusBadge";
import { LocomotiveSvg } from "../components/RollingStockSvg";

export function LocomotivesPage() {
  const { hasRole } = useAuth();
  const isAdmin = hasRole("ADMIN");
  const canManage = hasRole("ADMIN", "OPERATIONS_CONTROLLER", "YARD_MASTER");

  const [tab, setTab] = useState<"roster" | "classes">("roster");
  const [categoryFilter, setCategoryFilter] = useState<string>("ALL");
  const [search, setSearch] = useState("");

  const [classes, setClasses] = useState<LocomotiveClass[]>([]);
  const [locos, setLocos] = useState<Locomotive[]>([]);
  const [terminals, setTerminals] = useState<Terminal[]>([]);
  const [selectedLoco, setSelectedLoco] = useState<Locomotive | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);

  const [newLoco, setNewLoco] = useState({
    loco_number: "",
    class_id: "",
    railway_zone: "DFCR",
    loco_shed: "RE",
    status: "OPERATIONAL",
    current_terminal_id: "",
    dfc_authorized: true,
  });

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [clsList, locoList, termList] = await Promise.all([
        apiFetch<LocomotiveClass[]>("/locomotive-classes"),
        apiFetch<Locomotive[]>("/locomotives"),
        apiFetch<Terminal[]>("/terminals"),
      ]);
      setClasses(clsList);
      setLocos(locoList);
      setTerminals(termList);
      if (!newLoco.class_id && clsList.length > 0) {
        setNewLoco((prev) => ({ ...prev, class_id: String(clsList[0].id) }));
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Failed to load locomotive master.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleAddLoco = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setMsg(null);
    try {
      await apiFetch("/locomotives", {
        method: "POST",
        body: JSON.stringify({
          loco_number: newLoco.loco_number.trim().toUpperCase(),
          class_id: Number(newLoco.class_id),
          railway_zone: newLoco.railway_zone,
          loco_shed: newLoco.loco_shed,
          status: newLoco.status,
          current_terminal_id: newLoco.current_terminal_id
            ? Number(newLoco.current_terminal_id)
            : null,
          dfc_authorized: newLoco.dfc_authorized,
        }),
      });
      setMsg("Locomotive unit registered persistently.");
      setNewLoco({ ...newLoco, loco_number: "" });
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Unable to add locomotive.");
    }
  };

  const handleStatusChange = async (loco: Locomotive, nextStatus: string) => {
    setError(null);
    setMsg(null);
    try {
      await apiFetch(`/locomotives/${loco.id}`, {
        method: "PATCH",
        body: JSON.stringify({ status: nextStatus }),
      });
      setMsg(`Updated ${loco.loco_number} to ${nextStatus}.`);
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Failed to update locomotive.");
    }
  };

  const handleDeleteLoco = async (loco: Locomotive) => {
    setError(null);
    try {
      await apiFetch(`/locomotives/${loco.id}`, { method: "DELETE" });
      setMsg(`Removed ${loco.loco_number}.`);
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Delete failed.");
    }
  };

  const filteredLocos = locos.filter((l) => {
    const matchesSearch =
      !search.trim() ||
      l.loco_number.toLowerCase().includes(search.toLowerCase()) ||
      l.loco_class.class_code.toLowerCase().includes(search.toLowerCase()) ||
      l.loco_shed.toLowerCase().includes(search.toLowerCase());
    if (!matchesSearch) return false;
    if (categoryFilter === "ELECTRIC") return l.loco_class.traction_type === "ELECTRIC" && !l.loco_class.is_retired_class;
    if (categoryFilter === "DIESEL") return l.loco_class.traction_type === "DIESEL" && !l.loco_class.is_retired_class;
    if (categoryFilter === "SHUNTING") return l.loco_class.service_category === "SHUNTING";
    if (categoryFilter === "DFC") return l.dfc_authorized && l.loco_class.dfc_compatible;
    if (categoryFilter === "RETIRED")
      return l.loco_class.is_retired_class || l.status === "RETIRED" || l.status === "PRESERVED";
    return true;
  });

  if (loading) return <LoadingState message="Loading Indian Railways locomotive master..." />;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900 dark:text-white">
            Locomotive Management & Master Roster
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Electric (WAG-1..12B), Diesel (WDG-2..6G), Mixed-Duty (WDM), and Yard Shunters (WDS-4/6)
            with DFC route authorisation.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => void apiDownload("/reports/locomotives.csv", "ir_demo_locomotives.csv")}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 px-3 py-1.5 text-xs font-semibold text-slate-700 dark:text-slate-200 hover:bg-slate-50"
          >
            <Download className="h-3.5 w-3.5" /> Export CSV
          </button>
          <div className="inline-flex rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 p-1 text-xs font-semibold">
            <button
              type="button"
              onClick={() => setTab("roster")}
              className={`rounded-md px-3 py-1 ${
                tab === "roster" ? "bg-sky-700 text-white" : "text-slate-700 dark:text-slate-300"
              }`}
            >
              Active & Historical Roster ({locos.length})
            </button>
            <button
              type="button"
              onClick={() => setTab("classes")}
              className={`rounded-md px-3 py-1 ${
                tab === "classes" ? "bg-sky-700 text-white" : "text-slate-700 dark:text-slate-300"
              }`}
            >
              Class Specifications ({classes.length})
            </button>
          </div>
        </div>
      </div>

      {msg && (
        <div className="rounded-lg bg-emerald-50 border border-emerald-200 px-4 py-2.5 text-xs text-emerald-900">
          {msg}
        </div>
      )}
      {error && <ErrorState message={error} onRetry={loadData} />}

      {tab === "roster" && (
        <>
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-3">
            <div className="flex flex-wrap gap-1.5 text-xs font-semibold">
              {[
                { key: "ALL", label: "All Units" },
                { key: "ELECTRIC", label: "Electric Freight" },
                { key: "DIESEL", label: "Diesel Freight" },
                { key: "SHUNTING", label: "Shunting (WDS)" },
                { key: "DFC", label: "DFC Authorized" },
                { key: "RETIRED", label: "Retired / Preserved" },
              ].map((f) => (
                <button
                  key={f.key}
                  type="button"
                  onClick={() => setCategoryFilter(f.key)}
                  className={`rounded-lg px-2.5 py-1.5 ${
                    categoryFilter === f.key
                      ? "bg-sky-700 text-white"
                      : "bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300"
                  }`}
                >
                  {f.label}
                </button>
              ))}
            </div>
            <input
              type="text"
              placeholder="Search loco #, class, shed..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 px-3 py-1.5 text-xs w-60"
            />
          </div>

          {canManage && (
            <form
              onSubmit={handleAddLoco}
              className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-2.5 text-xs items-end"
            >
              <div>
                <label className="block font-semibold text-slate-600 dark:text-slate-400 mb-1">
                  Loco #
                </label>
                <input
                  required
                  placeholder="WAG12B-60399"
                  value={newLoco.loco_number}
                  onChange={(e) => setNewLoco({ ...newLoco, loco_number: e.target.value })}
                  className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 px-2.5 py-1.5"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-600 dark:text-slate-400 mb-1">
                  Class
                </label>
                <select
                  value={newLoco.class_id}
                  onChange={(e) => setNewLoco({ ...newLoco, class_id: e.target.value })}
                  className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 px-2 py-1.5"
                >
                  {classes.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.class_code} ({c.horsepower} HP)
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block font-semibold text-slate-600 dark:text-slate-400 mb-1">
                  Zone
                </label>
                <input
                  required
                  value={newLoco.railway_zone}
                  onChange={(e) => setNewLoco({ ...newLoco, railway_zone: e.target.value })}
                  className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 px-2.5 py-1.5"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-600 dark:text-slate-400 mb-1">
                  Shed
                </label>
                <input
                  required
                  value={newLoco.loco_shed}
                  onChange={(e) => setNewLoco({ ...newLoco, loco_shed: e.target.value })}
                  className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 px-2.5 py-1.5"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-600 dark:text-slate-400 mb-1">
                  Terminal
                </label>
                <select
                  value={newLoco.current_terminal_id}
                  onChange={(e) => setNewLoco({ ...newLoco, current_terminal_id: e.target.value })}
                  className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 px-2 py-1.5"
                >
                  <option value="">Pool / Unassigned</option>
                  {terminals.map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.code}
                    </option>
                  ))}
                </select>
              </div>
              <label className="flex items-center gap-2 font-semibold text-slate-700 dark:text-slate-300 pb-1.5">
                <input
                  type="checkbox"
                  checked={newLoco.dfc_authorized}
                  onChange={(e) => setNewLoco({ ...newLoco, dfc_authorized: e.target.checked })}
                />
                DFC Auth
              </label>
              <button
                type="submit"
                className="inline-flex items-center justify-center gap-1 rounded-lg bg-sky-700 px-3 py-2 font-semibold text-white hover:bg-sky-800"
              >
                <Plus className="h-3.5 w-3.5" /> Add Loco
              </button>
            </form>
          )}

          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
            {filteredLocos.map((loco) => {
              const cls = loco.loco_class;
              return (
                <div
                  key={loco.id}
                  className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-3"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-sm font-bold text-slate-900 dark:text-white">
                          {loco.loco_number}
                        </span>
                        <span className="rounded bg-sky-50 dark:bg-sky-950 px-1.5 py-0.5 text-[10px] font-bold text-sky-800 dark:text-sky-300">
                          {cls.class_code}
                        </span>
                      </div>
                      <p className="text-[11px] text-slate-500 dark:text-slate-400">
                        {cls.family_name} {cls.nickname ? `("${cls.nickname}")` : ""}
                      </p>
                    </div>
                    <StatusBadge value={loco.status} />
                  </div>

                  <div className="rounded-lg bg-slate-50 dark:bg-slate-950 p-2 border border-slate-100 dark:border-slate-800">
                    <LocomotiveSvg
                      tractionType={cls.traction_type}
                      classCode={cls.class_code}
                      retired={cls.is_retired_class || loco.status === "RETIRED"}
                    />
                  </div>

                  <div className="grid grid-cols-3 gap-2 text-center text-[11px] bg-slate-50 dark:bg-slate-800/60 rounded-lg p-2">
                    <div>
                      <span className="text-slate-500 dark:text-slate-400 block">Power</span>
                      <strong className="text-slate-900 dark:text-white">
                        {cls.horsepower.toLocaleString()} HP
                      </strong>
                    </div>
                    <div>
                      <span className="text-slate-500 dark:text-slate-400 block">Axle Load</span>
                      <strong className="text-slate-900 dark:text-white">
                        {cls.axle_load_tonnes} t
                      </strong>
                    </div>
                    <div>
                      <span className="text-slate-500 dark:text-slate-400 block">Tractive Eff.</span>
                      <strong className="text-slate-900 dark:text-white">
                        {cls.starting_tractive_effort_kn} kN
                      </strong>
                    </div>
                  </div>

                  <div className="text-[11px] text-slate-600 dark:text-slate-400 space-y-1">
                    <div>
                      Zone/Shed: <strong>{loco.railway_zone}</strong> / <strong>{loco.loco_shed}</strong>{" "}
                      • Max Speed: <strong>{cls.max_speed_kmph} km/h</strong>
                    </div>
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span
                        className={`rounded px-1.5 py-0.5 font-semibold ${
                          loco.dfc_authorized && cls.dfc_compatible
                            ? "bg-emerald-50 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300"
                            : "bg-amber-50 text-amber-800 dark:bg-amber-950 dark:text-amber-300"
                        }`}
                      >
                        {loco.dfc_authorized && cls.dfc_compatible
                          ? "DFC Cleared"
                          : "Non-DFC / Restricted"}
                      </span>
                      <span className="text-[10px] text-slate-400">{cls.signalling_compatibility}</span>
                    </div>
                    {cls.operating_restrictions && (
                      <p className="text-[11px] text-amber-700 dark:text-amber-400 flex items-start gap-1">
                        <ShieldAlert className="h-3.5 w-3.5 shrink-0 mt-0.5" />
                        {cls.operating_restrictions}
                      </p>
                    )}
                  </div>

                  <div className="flex items-center justify-between gap-2 pt-1 border-t border-slate-100 dark:border-slate-800 text-[11px]">
                    <button
                      type="button"
                      onClick={() => setSelectedLoco(selectedLoco?.id === loco.id ? null : loco)}
                      className="text-sky-700 dark:text-sky-400 font-semibold hover:underline inline-flex items-center gap-1"
                    >
                      <Wrench className="h-3 w-3" />
                      Maint ({loco.maintenance_logs.length})
                    </button>
                    {canManage && !cls.is_retired_class && (
                      <select
                        value={loco.status}
                        onChange={(e) => void handleStatusChange(loco, e.target.value)}
                        className="rounded border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 px-1.5 py-0.5 text-[11px]"
                      >
                        <option value="OPERATIONAL">OPERATIONAL</option>
                        <option value="ALLOCATED">ALLOCATED</option>
                        <option value="UNDER_MAINTENANCE">UNDER MAINTENANCE</option>
                        <option value="RETIRED">RETIRED</option>
                      </select>
                    )}
                    {isAdmin && (
                      <button
                        type="button"
                        onClick={() => void handleDeleteLoco(loco)}
                        className="text-rose-600 hover:text-rose-800"
                        title="Remove locomotive"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    )}
                  </div>

                  {selectedLoco?.id === loco.id && (
                    <div className="rounded-lg bg-slate-50 dark:bg-slate-950 p-2.5 text-[11px] space-y-1 border border-slate-200 dark:border-slate-800">
                      <div className="font-bold text-slate-800 dark:text-slate-200">
                        Maintenance & Shed Schedule
                      </div>
                      {loco.maintenance_logs.map((m) => (
                        <div key={m.id} className="text-slate-600 dark:text-slate-400">
                          <strong>{m.schedule_type}</strong> ({m.shed_code}): {m.summary}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </>
      )}

      {tab === "classes" && (
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 dark:divide-slate-800 text-xs">
            <thead className="bg-slate-50 dark:bg-slate-950 text-slate-600 dark:text-slate-400">
              <tr>
                <th className="px-4 py-3 text-left font-semibold">Class</th>
                <th className="px-4 py-3 text-left font-semibold">Category & Traction</th>
                <th className="px-4 py-3 text-right font-semibold">HP</th>
                <th className="px-4 py-3 text-right font-semibold">TE Start/Cont (kN)</th>
                <th className="px-4 py-3 text-right font-semibold">Axle / Total (t)</th>
                <th className="px-4 py-3 text-left font-semibold">Wheel / Brake</th>
                <th className="px-4 py-3 text-left font-semibold">DFC & Restrictions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {classes.map((c) => (
                <tr key={c.id} className={c.is_retired_class ? "opacity-70 bg-slate-50/50 dark:bg-slate-950/30" : ""}>
                  <td className="px-4 py-3">
                    <div className="font-mono font-bold text-slate-900 dark:text-white">
                      {c.class_code}
                    </div>
                    <div className="text-[11px] text-slate-500">{c.manufacturer}</div>
                  </td>
                  <td className="px-4 py-3">
                    <div className="font-semibold">{c.traction_type}</div>
                    <div className="text-[11px] text-slate-500">{c.service_category}</div>
                  </td>
                  <td className="px-4 py-3 text-right font-semibold">
                    {c.horsepower.toLocaleString()} HP
                  </td>
                  <td className="px-4 py-3 text-right">
                    {c.starting_tractive_effort_kn} / {c.continuous_tractive_effort_kn}
                  </td>
                  <td className="px-4 py-3 text-right">
                    {c.axle_load_tonnes}t / {c.total_weight_tonnes}t
                  </td>
                  <td className="px-4 py-3">
                    <div>{c.wheel_arrangement} ({c.traction_motors} TM)</div>
                    <div className="text-[11px] text-slate-500">{c.brake_system}</div>
                  </td>
                  <td className="px-4 py-3 max-w-xs">
                    <span
                      className={`inline-block rounded px-1.5 py-0.5 text-[10px] font-bold mb-1 ${
                        c.dfc_compatible
                          ? "bg-emerald-50 text-emerald-800"
                          : c.is_retired_class
                            ? "bg-rose-50 text-rose-800"
                            : "bg-amber-50 text-amber-800"
                      }`}
                    >
                      {c.is_retired_class
                        ? "RETIRED / HISTORICAL"
                        : c.dfc_compatible
                          ? "DFC COMPATIBLE"
                          : "CONVENTIONAL ONLY"}
                    </span>
                    <div className="text-[11px] text-slate-500">{c.operating_restrictions}</div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
