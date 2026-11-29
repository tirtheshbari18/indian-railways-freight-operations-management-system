const STATUS_STYLES: Record<string, string> = {
  BOOKED: "bg-slate-100 text-slate-800 border-slate-300",
  ALLOTTED: "bg-indigo-50 text-indigo-800 border-indigo-200",
  LOADING: "bg-amber-50 text-amber-800 border-amber-200",
  IN_TRANSIT: "bg-sky-50 text-sky-800 border-sky-200",
  ARRIVED: "bg-cyan-50 text-cyan-800 border-cyan-200",
  UNLOADING: "bg-violet-50 text-violet-800 border-violet-200",
  DELIVERED: "bg-emerald-50 text-emerald-800 border-emerald-200",
  DETAINED: "bg-rose-50 text-rose-800 border-rose-200",
  CANCELLED: "bg-zinc-100 text-zinc-600 border-zinc-300",
  // Wagon & rake statuses
  AVAILABLE: "bg-emerald-50 text-emerald-800 border-emerald-200",
  ALLOCATED: "bg-indigo-50 text-indigo-800 border-indigo-200",
  SICK_LINE: "bg-rose-50 text-rose-800 border-rose-200",
  FORMING: "bg-slate-100 text-slate-800 border-slate-300",
  LOADED: "bg-amber-50 text-amber-800 border-amber-200",
  DISPATCHED: "bg-sky-50 text-sky-800 border-sky-200",
  UNLOADED: "bg-violet-50 text-violet-800 border-violet-200",
  RELEASED: "bg-emerald-50 text-emerald-800 border-emerald-200",
  // Priorities
  ESSENTIAL: "bg-rose-100 text-rose-900 border-rose-300",
  PRIORITY: "bg-amber-100 text-amber-900 border-amber-300",
  STANDARD: "bg-slate-100 text-slate-700 border-slate-200",
};

export function StatusBadge({ value }: { value: string }) {
  const cls = STATUS_STYLES[value] || "bg-slate-100 text-slate-700 border-slate-200";
  return (
    <span
      className={`inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-semibold tracking-tight ${cls}`}
    >
      {value.replace(/_/g, " ")}
    </span>
  );
}
