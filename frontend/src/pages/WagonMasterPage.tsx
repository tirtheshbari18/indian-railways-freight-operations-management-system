import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Download, Search } from "lucide-react";
import { apiDownload, apiFetch, ApiError } from "../lib/api";
import type { WagonTypeSpec } from "../types";
import { ErrorState, LoadingState } from "../components/StateViews";
import { WagonSvg } from "../components/RollingStockSvg";

const CATEGORIES = ["ALL", "OPEN", "COVERED", "HOPPER", "FLAT", "TANK", "SPECIAL"];

export function WagonMasterPage() {
  const [wagonTypes, setWagonTypes] = useState<WagonTypeSpec[]>([]);
  const [category, setCategory] = useState("ALL");
  const [search, setSearch] = useState("");
  const [dfcOnly, setDfcOnly] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      if (category !== "ALL") params.set("category", category);
      if (dfcOnly) params.set("dfc_only", "true");
      if (search.trim()) params.set("search", search.trim());
      const rows = await apiFetch<WagonTypeSpec[]>(`/wagon-types?${params.toString()}`);
      setWagonTypes(rows);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Failed to load RDSO wagon catalogue.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [category, dfcOnly]);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900 dark:text-white">
            Complete RDSO Freight Wagon Master Catalogue
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Open, Covered, Hopper, Flat, Tank, and Specialised freight stock with axle-load, coupler,
            brake, and commodity rules.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Link
            to="/fleet"
            className="rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 px-3 py-1.5 text-xs font-semibold text-slate-700 dark:text-slate-200 hover:bg-slate-50"
          >
            Individual Wagon & Rake Register &rarr;
          </Link>
          <button
            type="button"
            onClick={() =>
              void apiDownload("/reports/wagon-catalogue.csv", "rdso_wagon_catalogue_demo.csv")
            }
            className="inline-flex items-center gap-1.5 rounded-lg bg-sky-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-sky-800"
          >
            <Download className="h-3.5 w-3.5" /> Export Catalogue CSV
          </button>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-3.5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-1.5 text-xs font-semibold">
          {CATEGORIES.map((cat) => (
            <button
              key={cat}
              type="button"
              onClick={() => setCategory(cat)}
              className={`rounded-lg px-2.5 py-1.5 ${
                category === cat
                  ? "bg-sky-700 text-white"
                  : "bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300"
              }`}
            >
              {cat}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-3 text-xs">
          <label className="flex items-center gap-1.5 font-semibold text-slate-700 dark:text-slate-300">
            <input
              type="checkbox"
              checked={dfcOnly}
              onChange={(e) => setDfcOnly(e.target.checked)}
            />
            DFC Compatible Only
          </label>
          <div className="relative">
            <Search className="h-3.5 w-3.5 text-slate-400 absolute left-2.5 top-2" />
            <input
              type="text"
              placeholder="Search code or cargo..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && void loadData()}
              className="rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 pl-8 pr-3 py-1.5 text-xs"
            />
          </div>
          <button
            type="button"
            onClick={() => void loadData()}
            className="rounded-lg bg-slate-900 dark:bg-slate-700 px-3 py-1.5 text-xs font-semibold text-white"
          >
            Search
          </button>
        </div>
      </div>

      {loading && <LoadingState />}
      {error && <ErrorState message={error} onRetry={loadData} />}

      {!loading && !error && (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {wagonTypes.map((w) => (
            <div
              key={w.id}
              className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-2.5 text-xs"
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <span className="font-mono text-sm font-bold text-sky-700 dark:text-sky-400">
                    {w.type_code}
                  </span>
                  <h3 className="font-semibold text-slate-900 dark:text-white">{w.full_name}</h3>
                </div>
                <span className="rounded bg-slate-100 dark:bg-slate-800 px-2 py-0.5 text-[10px] font-bold">
                  {w.category}
                </span>
              </div>

              <div className="rounded-lg bg-slate-50 dark:bg-slate-950 p-2 border border-slate-100 dark:border-slate-800">
                <WagonSvg category={w.category} code={w.type_code} />
              </div>

              <div className="grid grid-cols-4 gap-1.5 text-center bg-slate-50 dark:bg-slate-800/60 rounded-lg p-2 text-[11px]">
                <div>
                  <span className="text-slate-500 block">Tare</span>
                  <strong>{w.tare_tonnes}t</strong>
                </div>
                <div>
                  <span className="text-slate-500 block">Payload</span>
                  <strong className="text-emerald-700 dark:text-emerald-400">
                    {w.permissible_payload_tonnes}t
                  </strong>
                </div>
                <div>
                  <span className="text-slate-500 block">Axle</span>
                  <strong>{w.axle_load_tonnes}t</strong>
                </div>
                <div>
                  <span className="text-slate-500 block">Length</span>
                  <strong>{(w.length_mm / 1000).toFixed(2)}m</strong>
                </div>
              </div>

              <div className="text-[11px] text-slate-600 dark:text-slate-400 space-y-1">
                <div>
                  Bogie: <strong>{w.bogie_type}</strong> • Coupler: <strong>{w.coupler_type}</strong>
                </div>
                <div>
                  Brake: <strong>{w.brake_system}</strong> • Speed: <strong>{w.max_speed_kmph} km/h</strong>
                </div>
                <div>
                  Mechanism: <strong>{w.loading_unloading_mechanism}</strong>
                </div>
                <div className="flex flex-wrap gap-1 pt-1">
                  {w.compatible_commodities.split(",").map((c) => (
                    <span
                      key={c}
                      className="rounded bg-sky-50 dark:bg-sky-950 px-1.5 py-0.5 text-[10px] font-semibold text-sky-800 dark:text-sky-300"
                    >
                      {c.trim()}
                    </span>
                  ))}
                  {w.hazmat_class && (
                    <span className="rounded bg-rose-50 dark:bg-rose-950 px-1.5 py-0.5 text-[10px] font-bold text-rose-800 dark:text-rose-300">
                      HAZMAT: {w.hazmat_class}
                    </span>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
