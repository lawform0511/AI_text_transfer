"use client";

import { useRouter } from "next/navigation";

import JobStatusBadge from "@/components/JobStatusBadge";
import { SOURCE_TYPE_LABELS } from "@/lib/constants";
import {
  formatDateTimeShort,
  formatRecordingDuration,
  stripFileExtension,
} from "@/lib/format";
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
    <>
      {/* 모바일: 세로 줄바꿈 없는 카드 목록 */}
      <ul className="divide-y divide-slate-100 md:hidden">
        {jobs.map((item) => (
          <li key={item.job_id}>
            <button
              type="button"
              onClick={() => handleRowClick(item.job_id)}
              className="w-full px-1 py-3 text-left transition hover:bg-slate-50"
            >
              <div className="flex items-start justify-between gap-2">
                <p className="min-w-0 flex-1 truncate font-medium text-slate-800">
                  {stripFileExtension(item.original_filename)}
                </p>
                <JobStatusBadge status={item.status} />
              </div>
              <p className="mt-1.5 flex flex-wrap items-center gap-x-2 text-xs text-slate-500">
                <span className="whitespace-nowrap text-slate-600">
                  {SOURCE_TYPE_LABELS[item.source_type]}
                </span>
                <span aria-hidden className="text-slate-300">
                  ·
                </span>
                <span className="whitespace-nowrap">
                  {formatRecordingDuration(item.recording_duration_sec)}
                </span>
                <span aria-hidden className="text-slate-300">
                  ·
                </span>
                <span className="whitespace-nowrap">
                  {formatDateTimeShort(item.created_at)}
                </span>
              </p>
            </button>
          </li>
        ))}
      </ul>

      {/* 데스크톱: 테이블 */}
      <div className="hidden overflow-x-auto md:block">
        <table className="min-w-full text-left text-sm">
          <thead>
            <tr className="border-b border-slate-200 text-slate-500 text-center whitespace-nowrap px-3 py-2 font-medium">
              <th>파일명</th>
              <th>입력</th>
              <th>상태</th>
              <th>녹음 길이</th>
              <th>생성 시각</th>
            </tr>
          </thead>
          <tbody>
            {jobs.map((item) => (
              <tr
                key={item.job_id}
                onClick={() => handleRowClick(item.job_id)}
                className="text-center cursor-pointer border-b border-slate-100 transition hover:bg-slate-50"
              >
                <td className="text-left max-w-xs truncate px-3 py-2 font-medium text-slate-800">
                  {stripFileExtension(item.original_filename)}
                </td>
                <td className="whitespace-nowrap px-3 py-2 text-slate-600">
                  {SOURCE_TYPE_LABELS[item.source_type]}
                </td>
                <td className="whitespace-nowrap px-3 py-2">
                  <JobStatusBadge status={item.status} />
                </td>
                <td className="whitespace-nowrap px-3 py-2 text-slate-600">
                  {formatRecordingDuration(item.recording_duration_sec)}
                </td>
                <td className="whitespace-nowrap px-3 py-2 text-slate-500">
                  {formatDateTimeShort(item.created_at)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
