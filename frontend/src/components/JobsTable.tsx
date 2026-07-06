"use client";

import { useRouter } from "next/navigation";

import JobStatusBadge from "@/components/JobStatusBadge";
import { SOURCE_TYPE_LABELS } from "@/lib/constants";
import { formatDateTime, formatRecordingDuration } from "@/lib/format";
import type { JobListItem } from "@/lib/types";

type JobsTableProps = {
  jobs: JobListItem[];
  onRowClick?: (jobId: string) => void;
};

export default function JobsTable({ jobs, onRowClick }: JobsTableProps) {
  const router = useRouter();

  if (jobs.length === 0) {
    return null;
  }

  const handleRowClick = (jobId: string) => {
    if (onRowClick) {
      onRowClick(jobId);
      return;
    }
    router.push(`/jobs/${jobId}`);
  };

  return (
    <div className="overflow-x-auto">
      <table className="min-w-full text-left text-sm">
        <thead>
          <tr className="border-b border-slate-200 text-slate-500">
            <th className="px-2 py-2 font-medium">파일명</th>
            <th className="px-2 py-2 font-medium">입력</th>
            <th className="px-2 py-2 font-medium">상태</th>
            <th className="px-2 py-2 font-medium">녹음 길이</th>
            <th className="px-2 py-2 font-medium">생성 시각</th>
          </tr>
        </thead>
        <tbody>
          {jobs.map((item) => (
            <tr
              key={item.job_id}
              onClick={() => handleRowClick(item.job_id)}
              className="cursor-pointer border-b border-slate-100 transition hover:bg-slate-50"
            >
              <td className="max-w-xs truncate px-2 py-2 font-medium text-slate-800">
                {item.original_filename}
              </td>
              <td className="px-2 py-2 text-slate-600">
                {SOURCE_TYPE_LABELS[item.source_type]}
              </td>
              <td className="px-2 py-2">
                <JobStatusBadge status={item.status} />
              </td>
              <td className="px-2 py-2 text-slate-600">
                {formatRecordingDuration(item.recording_duration_sec)}
              </td>
              <td className="whitespace-nowrap px-2 py-2 text-slate-500">
                {formatDateTime(item.created_at)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
