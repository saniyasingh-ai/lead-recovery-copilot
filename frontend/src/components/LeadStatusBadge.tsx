import type { LeadStatus } from "@/lib/types";

const STYLES: Record<LeadStatus, string> = {
  New: "border-blue-200 bg-blue-50 text-blue-700",
  "Acknowledgement Sent": "border-sky-200 bg-sky-50 text-sky-700",
  "Follow-up Due": "border-amber-200 bg-amber-50 text-amber-800",
  Booked: "border-emerald-200 bg-emerald-50 text-emerald-700",
  Closed: "border-slate-200 bg-slate-100 text-slate-600",
};

export function LeadStatusBadge({
  status,
  testId,
}: {
  status: LeadStatus;
  testId?: string;
}) {
  return (
    <span
      data-testid={testId}
      className={`inline-flex items-center rounded-full border px-2.5 py-1 text-xs font-semibold ${STYLES[status]}`}
    >
      {status}
    </span>
  );
}
