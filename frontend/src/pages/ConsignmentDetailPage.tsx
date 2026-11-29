import { FormEvent, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Download, FileUp, Lock, Trash2 } from "lucide-react";
import { apiDownload, apiFetch, ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import { formatBytes, formatDateTime, formatInr } from "../lib/format";
import type { ConsignmentDetail, Rake } from "../types";
import { ErrorState, LoadingState, PermissionDeniedState } from "../components/StateViews";
import { StatusBadge } from "../components/StatusBadge";

const DELAY_REASONS = [
  { code: "", label: "No Delay / On Schedule" },
  { code: "LOCO_SHORTAGE", label: "Locomotive / Crew Shortage" },
  { code: "PATH_CONGESTION", label: "Sectional Path Congestion" },
  { code: "TIPPLER_CRANE_FAILURE", label: "Tippler / Crane Equipment Issue" },
  { code: "WEIGHBRIDGE_DELAY", label: "Weighbridge Queue Delay" },
  { code: "WEATHER_CAUTION_ORDER", label: "Weather / Engineering Caution Order" },
  { code: "DOCUMENTATION_HOLD", label: "Commercial / Forwarding Doc Hold" },
  { code: "YARD_SHUNTING_DELAY", label: "Yard Shunting Delay" },
  { code: "SICK_WAGON_DETACHMENT", label: "Sick Wagon Detachment" },
];

export function ConsignmentDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { hasRole } = useAuth();
  const canOperate = hasRole("ADMIN", "OPERATIONS_CONTROLLER", "YARD_MASTER", "COMMERCIAL_CLERK");
  const canUpload = hasRole("ADMIN", "OPERATIONS_CONTROLLER", "YARD_MASTER", "COMMERCIAL_CLERK");
  const canDeleteDoc = hasRole("ADMIN", "COMMERCIAL_CLERK");

  const [detail, setDetail] = useState<ConsignmentDetail | null>(null);
  const [rakes, setRakes] = useState<Rake[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [forbidden, setForbidden] = useState<string | null>(null);

  const [targetStatus, setTargetStatus] = useState("");
  const [rakeId, setRakeId] = useState("");
  const [delayReason, setDelayReason] = useState("");
  const [delayMinutes, setDelayMinutes] = useState("0");
  const [remarks, setRemarks] = useState("");
  const [actionMsg, setActionMsg] = useState<string | null>(null);
  const [actionErr, setActionErr] = useState<string | null>(null);

  const [docTitle, setDocTitle] = useState("");
  const [docType, setDocType] = useState("FORWARDING_NOTE");
  const [docVisibility, setDocVisibility] = useState("COMMERCIAL");
  const [docFile, setDocFile] = useState<File | null>(null);

  const loadDetail = async () => {
    setLoading(true);
    setError(null);
    setForbidden(null);
    try {
      const [cData, rList] = await Promise.all([
        apiFetch<ConsignmentDetail>(`/consignments/${id}`),
        apiFetch<Rake[]>("/rakes").catch(() => []),
      ]);
      setDetail(cData);
      setRakes(rList);
      setTargetStatus(cData.allowed_next_statuses[0] || "");
      setRakeId(cData.rake_id ? String(cData.rake_id) : "");
    } catch (err) {
      if (err instanceof ApiError && err.status === 403) {
        setForbidden(err.detail);
      } else {
        setError(err instanceof ApiError ? err.detail : "Failed to load consignment details.");
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadDetail();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const handleTransition = async (e: FormEvent) => {
    e.preventDefault();
    if (!detail || !targetStatus) return;
    setActionErr(null);
    setActionMsg(null);
    try {
      const updated = await apiFetch<ConsignmentDetail>(`/consignments/${detail.id}/transition`, {
        method: "POST",
        body: JSON.stringify({
          target_status: targetStatus,
          rake_id: rakeId ? Number(rakeId) : null,
          delay_reason_code: delayReason || null,
          delay_minutes: Number(delayMinutes || 0),
          remarks: remarks || null,
        }),
      });
      setDetail(updated);
      setTargetStatus(updated.allowed_next_statuses[0] || "");
      setDelayReason("");
      setDelayMinutes("0");
      setRemarks("");
      setActionMsg(`Consignment transitioned to ${updated.status}.`);
    } catch (err) {
      setActionErr(err instanceof ApiError ? err.detail : "Transition failed.");
    }
  };

  const handleUpload = async (e: FormEvent) => {
    e.preventDefault();
    if (!detail || !docFile) return;
    setActionErr(null);
    setActionMsg(null);
    const fd = new FormData();
    fd.append("doc_type", docType);
    fd.append("title", docTitle.trim());
    fd.append("visibility", docVisibility);
    fd.append("file", docFile);
    try {
      await apiFetch(`/consignments/${detail.id}/documents`, {
        method: "POST",
        body: fd,
      });
      setDocTitle("");
      setDocFile(null);
      setActionMsg("Document uploaded and SHA-256 checksum recorded.");
      await loadDetail();
    } catch (err) {
      setActionErr(err instanceof ApiError ? err.detail : "Upload failed.");
    }
  };

  const handleDeleteDoc = async (docId: number) => {
    setActionErr(null);
    try {
      await apiFetch(`/documents/${docId}`, { method: "DELETE" });
      await loadDetail();
    } catch (err) {
      setActionErr(err instanceof ApiError ? err.detail : "Delete failed.");
    }
  };

  if (loading) return <LoadingState />;
  if (forbidden) return <PermissionDeniedState detail={forbidden} />;
  if (error || !detail) return <ErrorState message={error || "Not found"} onRetry={loadDetail} />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <Link
            to="/consignments"
            className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <ArrowLeft className="h-3.5 w-3.5" /> Back
          </Link>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-xl font-bold font-mono text-slate-900">{detail.rr_number}</h1>
              <StatusBadge value={detail.status} />
              <StatusBadge value={detail.priority} />
            </div>
            <p className="text-xs text-slate-500 mt-0.5">
              {detail.origin_terminal?.code} ({detail.origin_terminal?.name}) &rarr;{" "}
              {detail.destination_terminal?.code} ({detail.destination_terminal?.name})
            </p>
          </div>
        </div>
      </div>

      {actionMsg && (
        <div className="rounded-lg bg-emerald-50 border border-emerald-200 px-4 py-2.5 text-xs font-medium text-emerald-900">
          {actionMsg}
        </div>
      )}
      {actionErr && (
        <div className="rounded-lg bg-rose-50 border border-rose-200 px-4 py-2.5 text-xs font-medium text-rose-900">
          {actionErr}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <div className="lg:col-span-2 rounded-xl border border-slate-200 bg-white p-5 space-y-4">
          <h2 className="text-sm font-bold text-slate-900">Consignment & Commercial Metadata</h2>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-4 text-xs">
            <div>
              <span className="text-slate-500 block">Commodity</span>
              <span className="font-semibold text-slate-900">{detail.commodity?.name}</span>
            </div>
            <div>
              <span className="text-slate-500 block">Weight / Wagons</span>
              <span className="font-semibold text-slate-900">
                {detail.weight_tonnes} t ({detail.wagon_count_requested} wagons)
              </span>
            </div>
            <div>
              <span className="text-slate-500 block">Assigned Rake</span>
              <span className="font-mono font-semibold text-slate-900">
                {detail.rake_number || "Unassigned"}
              </span>
            </div>
            <div>
              <span className="text-slate-500 block">Consignor</span>
              <span className="font-semibold text-slate-900">{detail.consignor?.name}</span>
              <span className="block text-[11px] text-slate-500">
                GSTIN: {detail.consignor?.gstin}
              </span>
            </div>
            <div>
              <span className="text-slate-500 block">Consignee</span>
              <span className="font-semibold text-slate-900">{detail.consignee?.name}</span>
              <span className="block text-[11px] text-slate-500">
                GSTIN: {detail.consignee?.gstin}
              </span>
            </div>
            <div>
              <span className="text-slate-500 block">Freight Charge</span>
              {detail.commercial_fields_masked ? (
                <span className="inline-flex items-center gap-1 font-semibold text-amber-700">
                  <Lock className="h-3.5 w-3.5" /> Protected by RBAC
                </span>
              ) : (
                <span className="font-bold text-slate-900">
                  {formatInr(detail.freight_amount_inr)}
                </span>
              )}
            </div>
          </div>

          <div className="border-t border-slate-100 pt-3 grid grid-cols-2 sm:grid-cols-3 gap-3 text-xs">
            <div>
              <span className="text-slate-500 block">Booked At</span>
              <span className="font-medium">{formatDateTime(detail.booked_at)}</span>
            </div>
            <div>
              <span className="text-slate-500 block">Expected Delivery</span>
              <span className="font-medium">{formatDateTime(detail.expected_delivery_at)}</span>
            </div>
            <div>
              <span className="text-slate-500 block">Total Delay</span>
              <span className="font-semibold text-rose-700">
                {detail.total_delay_minutes} min{" "}
                {detail.delay_reason_code ? `(${detail.delay_reason_code})` : ""}
              </span>
            </div>
          </div>
        </div>

        {/* Status Transition Panel */}
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-bold text-slate-900 mb-3">Workflow Transition</h2>
          {!canOperate ? (
            <p className="text-xs text-slate-500">
              Your role has read-only access to consignment status transitions.
            </p>
          ) : detail.allowed_next_statuses.length === 0 ? (
            <p className="text-xs text-slate-500">
              This consignment has reached terminal state (<strong>{detail.status}</strong>).
            </p>
          ) : (
            <form onSubmit={handleTransition} className="space-y-3 text-xs">
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Next Status</label>
                <select
                  value={targetStatus}
                  onChange={(e) => setTargetStatus(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-2.5 py-2"
                  required
                >
                  {detail.allowed_next_statuses.map((st) => (
                    <option key={st} value={st}>
                      {st.replace(/_/g, " ")}
                    </option>
                  ))}
                </select>
              </div>

              {targetStatus === "ALLOTTED" && (
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">Allot Rake</label>
                  <select
                    value={rakeId}
                    onChange={(e) => setRakeId(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-2.5 py-2"
                    required
                  >
                    <option value="">Select active rake...</option>
                    {rakes
                      .filter((r) => r.status !== "RELEASED")
                      .map((r) => (
                        <option key={r.id} value={r.id}>
                          {r.rake_number} ({r.status})
                        </option>
                      ))}
                  </select>
                </div>
              )}

              <div>
                <label className="block font-semibold text-slate-700 mb-1">
                  Delay Reason (if delayed/detained)
                </label>
                <select
                  value={delayReason}
                  onChange={(e) => setDelayReason(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-2.5 py-2"
                >
                  {DELAY_REASONS.map((d) => (
                    <option key={d.code} value={d.code}>
                      {d.label}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block font-semibold text-slate-700 mb-1">Delay (minutes)</label>
                <input
                  type="number"
                  min={0}
                  max={20000}
                  value={delayMinutes}
                  onChange={(e) => setDelayMinutes(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-2.5 py-2"
                />
              </div>

              <div>
                <label className="block font-semibold text-slate-700 mb-1">Event Remarks</label>
                <input
                  type="text"
                  value={remarks}
                  onChange={(e) => setRemarks(e.target.value)}
                  placeholder="Checkpoint or yard note..."
                  className="w-full rounded-lg border border-slate-300 px-2.5 py-2"
                />
              </div>

              <button
                type="submit"
                className="w-full rounded-lg bg-sky-700 px-4 py-2 font-semibold text-white hover:bg-sky-800"
              >
                Execute Transition
              </button>
            </form>
          )}
        </div>
      </div>

      {/* Milestones & Document Attachments */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-bold text-slate-900 mb-3">Delivery Milestones & Events</h2>
          <div className="space-y-3">
            {detail.events.map((ev) => (
              <div key={ev.id} className="border-l-2 border-sky-600 pl-3 py-1 text-xs">
                <div className="flex items-center justify-between gap-2">
                  <StatusBadge value={ev.event_type} />
                  <span className="text-slate-400">{formatDateTime(ev.occurred_at)}</span>
                </div>
                <p className="mt-1 text-slate-700">{ev.remarks}</p>
                {ev.delay_reason_code && (
                  <p className="text-rose-700 font-medium mt-0.5">
                    {ev.delay_reason_code} (+{ev.delay_minutes}m)
                  </p>
                )}
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-4">
          <h2 className="text-sm font-bold text-slate-900">Document Attachments & Metadata</h2>
          <div className="divide-y divide-slate-100">
            {detail.documents.map((doc) => (
              <div key={doc.id} className="py-2.5 flex items-center justify-between gap-2 text-xs">
                <div className="min-w-0">
                  <div className="font-semibold text-slate-900 truncate">{doc.title}</div>
                  <div className="text-[11px] text-slate-500">
                    {doc.doc_type} • {doc.file_name} ({formatBytes(doc.file_size_bytes)}) •{" "}
                    {doc.visibility}
                  </div>
                </div>
                <div className="flex items-center gap-1.5 shrink-0">
                  <button
                    type="button"
                    onClick={() =>
                      void apiDownload(`/documents/${doc.id}/download`, doc.file_name)
                    }
                    className="rounded border border-slate-300 px-2 py-1 text-[11px] font-semibold text-slate-700 hover:bg-slate-50 inline-flex items-center gap-1"
                  >
                    <Download className="h-3 w-3" /> Get
                  </button>
                  {canDeleteDoc && (
                    <button
                      type="button"
                      onClick={() => void handleDeleteDoc(doc.id)}
                      className="rounded border border-rose-200 px-2 py-1 text-[11px] font-semibold text-rose-700 hover:bg-rose-50"
                    >
                      <Trash2 className="h-3 w-3" />
                    </button>
                  )}
                </div>
              </div>
            ))}
            {detail.documents.length === 0 && (
              <p className="text-xs text-slate-500">No attachments visible for your role.</p>
            )}
          </div>

          {canUpload && (
            <form onSubmit={handleUpload} className="border-t border-slate-200 pt-3 space-y-2.5 text-xs">
              <div className="font-semibold text-slate-800 flex items-center gap-1.5">
                <FileUp className="h-4 w-4 text-sky-700" /> Attach Document (PDF, TXT, CSV, PNG, JSON)
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                <input
                  type="text"
                  required
                  placeholder="Document title"
                  value={docTitle}
                  onChange={(e) => setDocTitle(e.target.value)}
                  className="rounded-lg border border-slate-300 px-2.5 py-1.5"
                />
                <select
                  value={docType}
                  onChange={(e) => setDocType(e.target.value)}
                  className="rounded-lg border border-slate-300 px-2.5 py-1.5"
                >
                  <option value="FORWARDING_NOTE">Forwarding Note</option>
                  <option value="RAILWAY_RECEIPT_DRAFT">RR Draft</option>
                  <option value="WEIGHBRIDGE_SLIP">Weighbridge Slip</option>
                  <option value="CUSTOMS_CLEARANCE">Customs Clearance</option>
                  <option value="DELIVERY_ORDER">Delivery Order</option>
                  <option value="DAMAGE_MEMO">Damage Memo</option>
                </select>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                <select
                  value={docVisibility}
                  onChange={(e) => setDocVisibility(e.target.value)}
                  className="rounded-lg border border-slate-300 px-2.5 py-1.5"
                >
                  <option value="COMMERCIAL">COMMERCIAL (Restricted)</option>
                  <option value="OPERATIONAL">OPERATIONAL</option>
                  <option value="PUBLIC_PARTY">PUBLIC_PARTY</option>
                </select>
                <input
                  type="file"
                  required
                  onChange={(e) => setDocFile(e.target.files?.[0] || null)}
                  className="text-xs"
                />
              </div>
              <button
                type="submit"
                className="rounded-lg bg-slate-900 px-3 py-1.5 font-semibold text-white hover:bg-slate-800"
              >
                Upload Attachment
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
