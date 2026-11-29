import { FormEvent, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Eye, Lock, Plus, Search, X } from "lucide-react";
import { apiFetch, ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import { formatDateTime, formatInr } from "../lib/format";
import type { Commodity, Consignment, Party, Terminal } from "../types";
import { EmptyState, ErrorState, LoadingState } from "../components/StateViews";
import { StatusBadge } from "../components/StatusBadge";

const STATUS_OPTIONS = [
  "",
  "BOOKED",
  "ALLOTTED",
  "LOADING",
  "IN_TRANSIT",
  "ARRIVED",
  "UNLOADING",
  "DELIVERED",
  "DETAINED",
  "CANCELLED",
];

export function ConsignmentsPage() {
  const { hasRole } = useAuth();
  const canBook = hasRole("ADMIN", "OPERATIONS_CONTROLLER", "COMMERCIAL_CLERK");

  const [consignments, setConsignments] = useState<Consignment[]>([]);
  const [terminals, setTerminals] = useState<Terminal[]>([]);
  const [parties, setParties] = useState<Party[]>([]);
  const [commodities, setCommodities] = useState<Commodity[]>([]);

  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [originFilter, setOriginFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [showModal, setShowModal] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [form, setForm] = useState({
    consignor_id: "",
    consignee_id: "",
    origin_terminal_id: "",
    destination_terminal_id: "",
    commodity_id: "",
    wagon_count_requested: "42",
    weight_tonnes: "2500",
    distance_km: "750",
    priority: "STANDARD",
    remarks: "",
  });

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      if (search.trim()) params.set("search", search.trim());
      if (statusFilter) params.set("status", statusFilter);
      if (originFilter) params.set("origin_terminal_id", originFilter);

      const [cList, tList, pList, commList] = await Promise.all([
        apiFetch<Consignment[]>(`/consignments?${params.toString()}`),
        apiFetch<Terminal[]>("/terminals"),
        apiFetch<Party[]>("/parties"),
        apiFetch<Commodity[]>("/commodities"),
      ]);
      setConsignments(cList);
      setTerminals(tList);
      setParties(pList);
      setCommodities(commList);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Failed to fetch consignments.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [statusFilter, originFilter]);

  const handleSearchSubmit = (e: FormEvent) => {
    e.preventDefault();
    void loadData();
  };

  const handleCreate = async (e: FormEvent) => {
    e.preventDefault();
    setFormError(null);
    if (form.origin_terminal_id === form.destination_terminal_id) {
      setFormError("Origin and destination terminals must be different.");
      return;
    }
    setSubmitting(true);
    try {
      await apiFetch("/consignments", {
        method: "POST",
        body: JSON.stringify({
          consignor_id: Number(form.consignor_id),
          consignee_id: Number(form.consignee_id),
          origin_terminal_id: Number(form.origin_terminal_id),
          destination_terminal_id: Number(form.destination_terminal_id),
          commodity_id: Number(form.commodity_id),
          wagon_count_requested: Number(form.wagon_count_requested),
          weight_tonnes: Number(form.weight_tonnes),
          distance_km: Number(form.distance_km),
          priority: form.priority,
          remarks: form.remarks || null,
        }),
      });
      setShowModal(false);
      await loadData();
    } catch (err) {
      setFormError(err instanceof ApiError ? err.detail : "Unable to create consignment.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Freight Bookings & Consignment Search</h1>
          <p className="text-sm text-slate-500">
            Search demo RR references, inspect commercial visibility rules, and register freight indents.
          </p>
        </div>
        {canBook && (
          <button
            type="button"
            onClick={() => setShowModal(true)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-sky-700 px-3.5 py-2 text-xs font-semibold text-white hover:bg-sky-800"
          >
            <Plus className="h-4 w-4" />
            New Freight Booking
          </button>
        )}
      </div>

      <form
        onSubmit={handleSearchSubmit}
        className="rounded-xl border border-slate-200 bg-white p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3"
      >
        <div className="relative">
          <Search className="h-4 w-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search RR ref or remarks..."
            className="w-full rounded-lg border border-slate-300 pl-9 pr-3 py-2 text-xs focus:border-sky-600 focus:outline-none"
          />
        </div>

        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-lg border border-slate-300 px-3 py-2 text-xs bg-white"
        >
          {STATUS_OPTIONS.map((st) => (
            <option key={st || "ALL"} value={st}>
              {st ? `Status: ${st.replace(/_/g, " ")}` : "All Statuses"}
            </option>
          ))}
        </select>

        <select
          value={originFilter}
          onChange={(e) => setOriginFilter(e.target.value)}
          className="rounded-lg border border-slate-300 px-3 py-2 text-xs bg-white"
        >
          <option value="">All Origin Terminals</option>
          {terminals.map((t) => (
            <option key={t.id} value={t.id}>
              {t.code} — {t.name}
            </option>
          ))}
        </select>

        <button
          type="submit"
          className="rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800"
        >
          Apply Search
        </button>
      </form>

      {loading && <LoadingState />}
      {error && <ErrorState message={error} onRetry={loadData} />}
      {!loading && !error && consignments.length === 0 && (
        <EmptyState
          title="No matching consignments"
          description="Try clearing search filters or create a new freight booking."
        />
      )}

      {!loading && !error && consignments.length > 0 && (
        <div className="rounded-xl border border-slate-200 bg-white overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-xs">
            <thead className="bg-slate-50 text-slate-600">
              <tr>
                <th className="px-4 py-3 text-left font-semibold">RR Reference</th>
                <th className="px-4 py-3 text-left font-semibold">Corridor</th>
                <th className="px-4 py-3 text-left font-semibold">Commodity</th>
                <th className="px-4 py-3 text-left font-semibold">Consignor &rarr; Consignee</th>
                <th className="px-4 py-3 text-right font-semibold">Tonnes</th>
                <th className="px-4 py-3 text-right font-semibold">Freight</th>
                <th className="px-4 py-3 text-left font-semibold">Status</th>
                <th className="px-4 py-3 text-left font-semibold">Booked</th>
                <th className="px-4 py-3 text-right font-semibold">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {consignments.map((c) => (
                <tr key={c.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3 font-mono font-bold text-slate-900">
                    <div>{c.rr_number}</div>
                    <div className="mt-1">
                      <StatusBadge value={c.priority} />
                    </div>
                  </td>
                  <td className="px-4 py-3">
                    <div className="font-semibold text-slate-800">
                      {c.origin_terminal?.code} &rarr; {c.destination_terminal?.code}
                    </div>
                    <div className="text-[11px] text-slate-500">
                      {c.distance_km} km • {c.rake_number || "No rake allotted"}
                    </div>
                  </td>
                  <td className="px-4 py-3 text-slate-700">{c.commodity?.name}</td>
                  <td className="px-4 py-3">
                    <div className="font-medium text-slate-800">{c.consignor?.name}</div>
                    <div className="text-[11px] text-slate-500">&rarr; {c.consignee?.name}</div>
                  </td>
                  <td className="px-4 py-3 text-right font-semibold text-slate-800">
                    {c.weight_tonnes.toLocaleString("en-IN")} t
                  </td>
                  <td className="px-4 py-3 text-right">
                    {c.commercial_fields_masked ? (
                      <span className="inline-flex items-center gap-1 text-[11px] font-medium text-amber-700">
                        <Lock className="h-3 w-3" /> MASKED
                      </span>
                    ) : (
                      <span className="font-semibold text-slate-900">
                        {formatInr(c.freight_amount_inr)}
                      </span>
                    )}
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge value={c.status} />
                    {c.total_delay_minutes > 0 && (
                      <div className="text-[11px] text-rose-700 mt-0.5">
                        +{c.total_delay_minutes}m delay
                      </div>
                    )}
                  </td>
                  <td className="px-4 py-3 text-slate-500">{formatDateTime(c.booked_at)}</td>
                  <td className="px-4 py-3 text-right">
                    <Link
                      to={`/consignments/${c.id}`}
                      className="inline-flex items-center gap-1 rounded-md border border-slate-300 px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-100"
                    >
                      <Eye className="h-3.5 w-3.5" />
                      Inspect
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {showModal && (
        <div className="fixed inset-0 z-50 bg-slate-950/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-xl w-full p-6 shadow-xl max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-base font-bold text-slate-900">Register New Freight Booking (Demo)</h2>
              <button type="button" onClick={() => setShowModal(false)}>
                <X className="h-5 w-5 text-slate-500" />
              </button>
            </div>
            <form onSubmit={handleCreate} className="space-y-3 text-xs">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">Consignor</label>
                  <select
                    required
                    value={form.consignor_id}
                    onChange={(e) => setForm({ ...form, consignor_id: e.target.value })}
                    className="w-full rounded-lg border border-slate-300 px-2.5 py-2"
                  >
                    <option value="">Select consignor...</option>
                    {parties.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.name}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">Consignee</label>
                  <select
                    required
                    value={form.consignee_id}
                    onChange={(e) => setForm({ ...form, consignee_id: e.target.value })}
                    className="w-full rounded-lg border border-slate-300 px-2.5 py-2"
                  >
                    <option value="">Select consignee...</option>
                    {parties.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.name}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">Origin Terminal</label>
                  <select
                    required
                    value={form.origin_terminal_id}
                    onChange={(e) => setForm({ ...form, origin_terminal_id: e.target.value })}
                    className="w-full rounded-lg border border-slate-300 px-2.5 py-2"
                  >
                    <option value="">Select origin...</option>
                    {terminals.map((t) => (
                      <option key={t.id} value={t.id}>
                        {t.code} — {t.name}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">Destination Terminal</label>
                  <select
                    required
                    value={form.destination_terminal_id}
                    onChange={(e) => setForm({ ...form, destination_terminal_id: e.target.value })}
                    className="w-full rounded-lg border border-slate-300 px-2.5 py-2"
                  >
                    <option value="">Select destination...</option>
                    {terminals.map((t) => (
                      <option key={t.id} value={t.id}>
                        {t.code} — {t.name}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">Commodity</label>
                  <select
                    required
                    value={form.commodity_id}
                    onChange={(e) => setForm({ ...form, commodity_id: e.target.value })}
                    className="w-full rounded-lg border border-slate-300 px-2.5 py-2"
                  >
                    <option value="">Select commodity...</option>
                    {commodities.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name} (Class {c.tariff_class})
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">Priority</label>
                  <select
                    value={form.priority}
                    onChange={(e) => setForm({ ...form, priority: e.target.value })}
                    className="w-full rounded-lg border border-slate-300 px-2.5 py-2"
                  >
                    <option value="STANDARD">STANDARD</option>
                    <option value="PRIORITY">PRIORITY</option>
                    <option value="ESSENTIAL">ESSENTIAL</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">Wagons</label>
                  <input
                    type="number"
                    min={1}
                    max={60}
                    required
                    value={form.wagon_count_requested}
                    onChange={(e) => setForm({ ...form, wagon_count_requested: e.target.value })}
                    className="w-full rounded-lg border border-slate-300 px-2.5 py-2"
                  />
                </div>
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">Weight (t)</label>
                  <input
                    type="number"
                    min={5}
                    max={5000}
                    step="0.1"
                    required
                    value={form.weight_tonnes}
                    onChange={(e) => setForm({ ...form, weight_tonnes: e.target.value })}
                    className="w-full rounded-lg border border-slate-300 px-2.5 py-2"
                  />
                </div>
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">Distance (km)</label>
                  <input
                    type="number"
                    min={10}
                    max={4500}
                    step="1"
                    required
                    value={form.distance_km}
                    onChange={(e) => setForm({ ...form, distance_km: e.target.value })}
                    className="w-full rounded-lg border border-slate-300 px-2.5 py-2"
                  />
                </div>
              </div>

              <div>
                <label className="block font-semibold text-slate-700 mb-1">Operational Remarks</label>
                <textarea
                  rows={2}
                  value={form.remarks}
                  onChange={(e) => setForm({ ...form, remarks: e.target.value })}
                  className="w-full rounded-lg border border-slate-300 px-2.5 py-2"
                />
              </div>

              {formError && (
                <div className="rounded-lg bg-rose-50 border border-rose-200 px-3 py-2 text-rose-800">
                  {formError}
                </div>
              )}

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="rounded-lg border border-slate-300 px-4 py-2 font-semibold text-slate-700"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="rounded-lg bg-sky-700 px-4 py-2 font-semibold text-white hover:bg-sky-800 disabled:opacity-60"
                >
                  {submitting ? "Booking..." : "Create Booking"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
