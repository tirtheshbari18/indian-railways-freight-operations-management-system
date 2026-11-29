import { useEffect, useState } from "react";
import { Search } from "lucide-react";
import { apiFetch, ApiError } from "../lib/api";
import type { DfcCorridor, DfcStation, FreightTrain, TrackSection } from "../types";
import { ErrorState, LoadingState } from "../components/StateViews";
import { DfcCorridorMap } from "../components/DfcCorridorMap";
import { StatusBadge } from "../components/StatusBadge";

export function DfcNetworkPage() {
  const [corridors, setCorridors] = useState<DfcCorridor[]>([]);
  const [stations, setStations] = useState<DfcStation[]>([]);
  const [sections, setSections] = useState<TrackSection[]>([]);
  const [trains, setTrains] = useState<FreightTrain[]>([]);

  const [selectedTab, setSelectedTab] = useState<"WDFC" | "EDFC" | "BOTH">("BOTH");
  const [showProposed, setShowProposed] = useState(true);
  const [stationSearch, setStationSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadNetwork = async () => {
    setLoading(true);
    setError(null);
    try {
      const [cList, sList, secList, tList] = await Promise.all([
        apiFetch<DfcCorridor[]>("/dfc/corridors"),
        apiFetch<DfcStation[]>("/dfc/stations"),
        apiFetch<TrackSection[]>("/dfc/sections"),
        apiFetch<FreightTrain[]>("/freight-trains"),
      ]);
      setCorridors(cList);
      setStations(sList);
      setSections(secList);
      setTrains(tList);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Failed to load DFC network.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadNetwork();
  }, []);

  if (loading) return <LoadingState message="Loading Western & Eastern DFC operational maps..." />;
  if (error) return <ErrorState message={error} onRetry={loadNetwork} />;

  const wdfc = corridors.find((c) => c.code === "WDFC");
  const edfc = corridors.find((c) => c.code === "EDFC");
  const proposed = corridors.find((c) => c.code === "EDFC-PROPOSED");

  const wdfcStations = wdfc ? stations.filter((s) => s.corridor_id === wdfc.id) : [];
  const edfcStations = edfc ? stations.filter((s) => s.corridor_id === edfc.id) : [];
  const propStations = proposed ? stations.filter((s) => s.corridor_id === proposed.id) : [];

  const wdfcSections = wdfc ? sections.filter((s) => s.corridor_id === wdfc.id) : [];
  const edfcSections = edfc ? sections.filter((s) => s.corridor_id === edfc.id) : [];
  const propSections = proposed ? sections.filter((s) => s.corridor_id === proposed.id) : [];

  const filteredStations = stations.filter(
    (s) =>
      !stationSearch.trim() ||
      s.station_code.toLowerCase().includes(stationSearch.toLowerCase()) ||
      s.station_name.toLowerCase().includes(stationSearch.toLowerCase())
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900 dark:text-white">
            Dedicated Freight Corridor (DFC) Network Operations
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Separate operational maps for Western DFC (JNPT–Dadri) & Eastern DFC (Ludhiana–Sonnagar)
            with chainage, OHE, loop capacity, and proposed planning layer separation.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <div className="inline-flex rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 p-1 font-semibold">
            {(["BOTH", "WDFC", "EDFC"] as const).map((t) => (
              <button
                key={t}
                type="button"
                onClick={() => setSelectedTab(t)}
                className={`rounded-md px-2.5 py-1 ${
                  selectedTab === t ? "bg-sky-700 text-white" : "text-slate-700 dark:text-slate-300"
                }`}
              >
                {t === "BOTH" ? "Dual Maps" : t}
              </button>
            ))}
          </div>
          <label className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 px-3 py-1.5 font-semibold">
            <input
              type="checkbox"
              checked={showProposed}
              onChange={(e) => setShowProposed(e.target.checked)}
            />
            Show Proposed Planning Layer
          </label>
        </div>
      </div>

      {/* Search Bar */}
      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-3 flex flex-wrap items-center justify-between gap-3 text-xs">
        <div className="relative w-full sm:w-80">
          <Search className="h-4 w-4 text-slate-400 absolute left-3 top-2" />
          <input
            type="text"
            value={stationSearch}
            onChange={(e) => setStationSearch(e.target.value)}
            placeholder="Highlight DFC station code or name (e.g. N-BRC, N-DDU)..."
            className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 pl-9 pr-3 py-1.5"
          />
        </div>
        <div className="flex flex-wrap items-center gap-4 text-[11px] text-slate-600 dark:text-slate-400">
          <span>🟦 WDFC Operational</span>
          <span>🟩 EDFC Operational</span>
          <span>🟧 Moderate / 🟥 High Congestion</span>
          <span>🟪 Dashed = Proposed (Non-Operational)</span>
        </div>
      </div>

      {/* Separate Operational Maps */}
      <div
        className={`grid gap-5 ${
          selectedTab === "BOTH" ? "grid-cols-1 xl:grid-cols-2" : "grid-cols-1"
        }`}
      >
        {(selectedTab === "BOTH" || selectedTab === "WDFC") && wdfc && (
          <DfcCorridorMap
            corridor={wdfc}
            stations={wdfcStations}
            sections={wdfcSections}
            trains={trains.filter((t) => t.corridor?.code === "WDFC")}
            highlightCode={stationSearch}
            mapColor="#0284c7"
          />
        )}
        {(selectedTab === "BOTH" || selectedTab === "EDFC") && edfc && (
          <DfcCorridorMap
            corridor={edfc}
            stations={edfcStations}
            sections={edfcSections}
            trains={trains.filter((t) => t.corridor?.code === "EDFC")}
            proposedStations={showProposed ? propStations : []}
            proposedSections={showProposed ? propSections : []}
            highlightCode={stationSearch}
            mapColor="#059669"
          />
        )}
      </div>

      {/* Station & Chainage Table */}
      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-x-auto">
        <div className="px-4 py-3 border-b border-slate-200 dark:border-slate-800">
          <h2 className="text-sm font-bold text-slate-900 dark:text-white">
            DFC Stations, Chainages, Loops, OHE & Interchange Points ({filteredStations.length})
          </h2>
        </div>
        <table className="min-w-full divide-y divide-slate-200 dark:divide-slate-800 text-xs">
          <thead className="bg-slate-50 dark:bg-slate-950 text-slate-600 dark:text-slate-400">
            <tr>
              <th className="px-4 py-2.5 text-left font-semibold">Code</th>
              <th className="px-4 py-2.5 text-left font-semibold">Station / Junction</th>
              <th className="px-4 py-2.5 text-right font-semibold">Chainage (km)</th>
              <th className="px-4 py-2.5 text-left font-semibold">Type & IR Link</th>
              <th className="px-4 py-2.5 text-left font-semibold">Loops / Max Len</th>
              <th className="px-4 py-2.5 text-left font-semibold">OHE / Depot</th>
              <th className="px-4 py-2.5 text-left font-semibold">Section Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
            {filteredStations.map((s) => (
              <tr key={s.id}>
                <td className="px-4 py-2.5 font-mono font-bold text-sky-700 dark:text-sky-400">
                  {s.station_code}
                </td>
                <td className="px-4 py-2.5">
                  <div className="font-semibold text-slate-900 dark:text-white">{s.station_name}</div>
                  <div className="text-[11px] text-slate-500">{s.state}</div>
                </td>
                <td className="px-4 py-2.5 text-right font-mono">{s.chainage_km.toFixed(1)}</td>
                <td className="px-4 py-2.5">
                  <div>{s.station_type}</div>
                  {s.ir_interchange_code && (
                    <div className="text-[11px] text-indigo-600 dark:text-indigo-400">
                      IR Link: {s.ir_interchange_code}
                    </div>
                  )}
                </td>
                <td className="px-4 py-2.5">
                  {s.loop_lines_count} loops • {s.max_train_length_m}m
                </td>
                <td className="px-4 py-2.5 text-[11px]">
                  {s.has_ohe_substation ? "⚡ OHE TSS " : "— "}
                  {s.has_maintenance_depot ? "• 🔧 Depot" : ""}
                </td>
                <td className="px-4 py-2.5">
                  <StatusBadge value={s.section_status} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
