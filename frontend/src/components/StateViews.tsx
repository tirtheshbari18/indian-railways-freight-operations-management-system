import { AlertCircle, Inbox, Loader2, ShieldAlert } from "lucide-react";

export function LoadingState({ message = "Loading operational records..." }: { message?: string }) {
  return (
    <div className="flex flex-col items-center justify-center py-16 text-slate-500">
      <Loader2 className="h-8 w-8 animate-spin text-sky-700 mb-3" />
      <p className="text-sm font-medium">{message}</p>
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center">
      <Inbox className="mx-auto h-10 w-10 text-slate-400 mb-3" />
      <h3 className="text-sm font-semibold text-slate-900">{title}</h3>
      <p className="mt-1 text-sm text-slate-500 max-w-md mx-auto">{description}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function ErrorState({
  message,
  onRetry,
}: {
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div className="rounded-xl border border-rose-200 bg-rose-50 p-6 flex items-start gap-3">
      <AlertCircle className="h-5 w-5 text-rose-600 shrink-0 mt-0.5" />
      <div className="flex-1">
        <h3 className="text-sm font-semibold text-rose-900">Unable to load data</h3>
        <p className="mt-1 text-sm text-rose-800">{message}</p>
        {onRetry && (
          <button
            type="button"
            onClick={onRetry}
            className="mt-3 rounded-lg bg-rose-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-rose-800"
          >
            Retry Request
          </button>
        )}
      </div>
    </div>
  );
}

export function PermissionDeniedState({ detail }: { detail?: string }) {
  return (
    <div className="rounded-xl border border-amber-300 bg-amber-50 p-8 text-center max-w-xl mx-auto my-8">
      <ShieldAlert className="mx-auto h-10 w-10 text-amber-700 mb-3" />
      <h3 className="text-base font-semibold text-amber-950">Permission Denied (RBAC Policy)</h3>
      <p className="mt-2 text-sm text-amber-900">
        {detail ||
          "Your current role does not have authorization to view or modify this resource. Contact an administrator if access is required."}
      </p>
    </div>
  );
}
