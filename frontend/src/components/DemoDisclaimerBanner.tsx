import { AlertTriangle } from "lucide-react";

export function DemoDisclaimerBanner() {
  return (
    <div className="bg-amber-50 border-b border-amber-200 px-4 py-2 text-xs text-amber-950 flex flex-wrap items-center justify-between gap-2">
      <div className="flex items-center gap-2 font-medium">
        <AlertTriangle className="h-4 w-4 text-amber-600 shrink-0" />
        <span>
          <strong>DEMO PROTOTYPE ONLY:</strong> Uses synthetic sample data. Not connected to Indian
          Railways FOIS, ICMS, RailTel, or live CRIS production systems.
        </span>
      </div>
      <span className="inline-flex items-center rounded bg-amber-200/70 px-2 py-0.5 text-[11px] font-semibold text-amber-900">
        ADAPTER: MOCK_DEMO
      </span>
    </div>
  );
}
