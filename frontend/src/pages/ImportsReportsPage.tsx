import { FormEvent, useState } from "react";
import { Download, FileSpreadsheet, FileText, Upload } from "lucide-react";
import { apiDownload, apiFetch, ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import type { ImportResult } from "../types";

export function ImportsReportsPage() {
  const { hasRole } = useAuth();
  const canImportConsignments = hasRole("ADMIN", "OPERATIONS_CONTROLLER", "COMMERCIAL_CLERK");
  const canImportWagons = hasRole("ADMIN", "OPERATIONS_CONTROLLER", "YARD_MASTER");
  const canExportWagons = !hasRole("CUSTOMER_VIEWER");

  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [jsonFile, setJsonFile] = useState<File | null>(null);
  const [importResult, setImportResult] = useState<ImportResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const handleCsvImport = async (e: FormEvent) => {
    e.preventDefault();
    if (!csvFile) return;
    setBusy(true);
    setError(null);
    const fd = new FormData();
    fd.append("file", csvFile);
    try {
      const res = await apiFetch<ImportResult>("/imports/consignments-csv", {
        method: "POST",
        body: fd,
      });
      setImportResult(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "CSV import failed.");
    } finally {
      setBusy(false);
    }
  };

  const handleJsonImport = async (e: FormEvent) => {
    e.preventDefault();
    if (!jsonFile) return;
    setBusy(true);
    setError(null);
    const fd = new FormData();
    fd.append("file", jsonFile);
    try {
      const res = await apiFetch<ImportResult>("/imports/wagons-json", {
        method: "POST",
        body: fd,
      });
      setImportResult(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "JSON import failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Bulk Imports & Operational Reports</h1>
        <p className="text-sm text-slate-500">
          Export RBAC-filtered CSV/PDF reports and bulk import synthetic consignments or wagons using
          validated templates.
        </p>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-xs font-medium text-rose-900">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-3">
          <div className="flex items-center gap-2 text-sm font-bold text-slate-900">
            <FileSpreadsheet className="h-4 w-4 text-emerald-700" />
            Consignments CSV Export
          </div>
          <p className="text-xs text-slate-500">
            Exports consignments visible to your role. Commercial freight rates are automatically
            masked if your role lacks commercial clearance.
          </p>
          <button
            type="button"
            onClick={() =>
              void apiDownload("/reports/consignments.csv", "foms_demo_consignments.csv").catch(
                (e) => setError(e.detail || "Export failed")
              )
            }
            className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-800"
          >
            <Download className="h-3.5 w-3.5" /> Download Consignments CSV
          </button>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-3">
          <div className="flex items-center gap-2 text-sm font-bold text-slate-900">
            <FileText className="h-4 w-4 text-rose-700" />
            Freight Summary PDF
          </div>
          <p className="text-xs text-slate-500">
            Generates a formatted ReportLab PDF summary clearly stamped as a simulated non-FOIS
            prototype report.
          </p>
          <button
            type="button"
            onClick={() =>
              void apiDownload("/reports/freight-summary.pdf", "foms_demo_freight_summary.pdf").catch(
                (e) => setError(e.detail || "PDF export failed")
              )
            }
            className="inline-flex items-center gap-1.5 rounded-lg bg-sky-700 px-3.5 py-2 text-xs font-semibold text-white hover:bg-sky-800"
          >
            <Download className="h-3.5 w-3.5" /> Generate PDF Report
          </button>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-3">
          <div className="flex items-center gap-2 text-sm font-bold text-slate-900">
            <FileSpreadsheet className="h-4 w-4 text-indigo-700" />
            Wagon Fleet CSV Export
          </div>
          <p className="text-xs text-slate-500">
            Exports rolling stock register with wagon types, tare/capacity, current terminal, and
            TXR sick-line status.
          </p>
          <button
            type="button"
            disabled={!canExportWagons}
            onClick={() =>
              void apiDownload("/reports/wagons.csv", "foms_demo_wagons.csv").catch((e) =>
                setError(e.detail || "Export failed")
              )
            }
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-800 hover:bg-slate-50 disabled:opacity-50"
          >
            <Download className="h-3.5 w-3.5" />{" "}
            {canExportWagons ? "Download Wagons CSV" : "Restricted (Staff Only)"}
          </button>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-3">
          <div className="flex items-center gap-2 text-sm font-bold text-slate-900">
            <FileSpreadsheet className="h-4 w-4 text-sky-700" />
            DFC Trains & Master Catalogues
          </div>
          <p className="text-xs text-slate-500">
            Export active DFC & conventional freight trains, locomotive roster, and RDSO wagon
            specification catalogue.
          </p>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() =>
                void apiDownload("/reports/dfc-performance.csv", "dfc_freight_trains_report.csv")
              }
              className="rounded-lg bg-sky-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-sky-800"
            >
              DFC Trains CSV
            </button>
            <button
              type="button"
              onClick={() =>
                void apiDownload("/reports/locomotives.csv", "ir_demo_locomotives.csv")
              }
              className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-800 hover:bg-slate-50"
            >
              Locomotives CSV
            </button>
            <button
              type="button"
              onClick={() =>
                void apiDownload("/reports/wagon-catalogue.csv", "rdso_wagon_catalogue_demo.csv")
              }
              className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-800 hover:bg-slate-50"
            >
              RDSO Wagons CSV
            </button>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-4">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-sm font-bold text-slate-900">Import Consignments (CSV)</h2>
            <button
              type="button"
              onClick={() =>
                void apiDownload(
                  "/imports/templates/consignments.csv",
                  "consignments_import_template.csv"
                )
              }
              className="text-xs font-semibold text-sky-700 hover:underline"
            >
              Download Sample CSV Template
            </button>
          </div>
          {canImportConsignments ? (
            <form onSubmit={handleCsvImport} className="space-y-3 text-xs">
              <input
                type="file"
                accept=".csv"
                required
                onChange={(e) => setCsvFile(e.target.files?.[0] || null)}
                className="block w-full text-xs"
              />
              <button
                type="submit"
                disabled={busy}
                className="inline-flex items-center gap-1.5 rounded-lg bg-sky-700 px-3.5 py-2 font-semibold text-white hover:bg-sky-800 disabled:opacity-60"
              >
                <Upload className="h-3.5 w-3.5" /> Validate & Import CSV
              </button>
            </form>
          ) : (
            <p className="text-xs text-slate-500">
              Requires Admin, Operations Controller, or Commercial Clerk role.
            </p>
          )}
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-4">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-sm font-bold text-slate-900">Import Wagons (JSON)</h2>
            <button
              type="button"
              onClick={() =>
                void apiDownload("/imports/templates/wagons.json", "wagons_import_template.json")
              }
              className="text-xs font-semibold text-sky-700 hover:underline"
            >
              Download Sample JSON Template
            </button>
          </div>
          {canImportWagons ? (
            <form onSubmit={handleJsonImport} className="space-y-3 text-xs">
              <input
                type="file"
                accept=".json"
                required
                onChange={(e) => setJsonFile(e.target.files?.[0] || null)}
                className="block w-full text-xs"
              />
              <button
                type="submit"
                disabled={busy}
                className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3.5 py-2 font-semibold text-white hover:bg-slate-800 disabled:opacity-60"
              >
                <Upload className="h-3.5 w-3.5" /> Validate & Import JSON
              </button>
            </form>
          ) : (
            <p className="text-xs text-slate-500">
              Requires Admin, Operations Controller, or Yard Master role.
            </p>
          )}
        </div>
      </div>

      {importResult && (
        <div className="rounded-xl border border-slate-200 bg-white p-5 text-xs space-y-2">
          <h3 className="text-sm font-bold text-slate-900">Import Validation Summary</h3>
          <p>
            Imported: <strong className="text-emerald-700">{importResult.imported_count}</strong> •
            Skipped: <strong className="text-rose-700">{importResult.skipped_count}</strong>
          </p>
          {importResult.created_ids.length > 0 && (
            <p className="text-slate-600">Created: {importResult.created_ids.join(", ")}</p>
          )}
          {importResult.errors.length > 0 && (
            <div className="mt-2 rounded-lg bg-rose-50 border border-rose-200 p-3 space-y-1 text-rose-900">
              {importResult.errors.map((err, i) => (
                <div key={i}>
                  Row {err.row_number} ({err.identifier}): {err.error}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
