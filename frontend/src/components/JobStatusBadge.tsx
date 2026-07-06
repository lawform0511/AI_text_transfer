import type { JobStatus } from "@/lib/types";
import { JOB_STATUS_LABELS } from "@/lib/constants";

type JobStatusBadgeProps = {
  status: JobStatus;
};

export default function JobStatusBadge({ status }: JobStatusBadgeProps) {
  const className =
    status === "completed"
      ? "bg-green-100 text-green-700"
      : status === "failed"
        ? "bg-red-100 text-red-700"
        : "bg-slate-100 text-slate-600";

  return (
    <span
      className={`inline-block rounded-full px-2 py-0.5 text-xs font-medium ${className}`}
    >
      {JOB_STATUS_LABELS[status]}
    </span>
  );
}
