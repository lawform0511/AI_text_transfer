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
      {/* 모바일: 카드 목록 */}
      <ul className="space-y-3 md:hidden">
        {jobs.map((item) => (
          <li key={item.job_id}>
            <button
              type="button"
              onClick={() => handleRowClick(item.job_id)}
              className="w-full rounded-xl border border-slate-200 bg-slate-50 p-4 text-left transition active:bg-white"
            >
              <div className="flex items-start justify-between gap-3">
                <p className="min-w-0 flex-1 truncate text-sm font-semibold leading-snug text-slate-900">
                  {stripFileExtension(item.original_filename)}
                </p>
                <JobStatusBadge status={item.status} />
              </div>
              <p className="mt-3 flex flex-wrap items-center gap-x-2 text-xs text-slate-500">
                <span className="whitespace-nowrap font-medium text-slate-700">
                  {SOURCE_TYPE_LABELS[item.source_type]}
                </span>
                <span aria-hidden className="text-slate-300">
                  ·
                </span>
                <span className="whitespace-nowrap font-medium text-slate-700">
                  {formatRecordingDuration(item.recording_duration_sec)}
                </span>
                <span aria-hidden className="text-slate-300">
                  ·
                </span>
                <span className="whitespace-nowrap font-medium text-slate-700">
                  {formatDateTimeShort(item.created_at)}
                </span>
              </p>
            </button>
          </li>
        ))}
      </ul>

      {/* 태블릿·PC: 테이블 */}
      <div className="hidden overflow-x-auto md:block">
        <table className="w-full min-w-[720px] text-left text-sm">
          <thead>
            <tr className="border-b border-slate-200 text-slate-500">
              <th className="whitespace-nowrap px-3 py-2 font-medium">파일명</th>
              <th className="whitespace-nowrap px-3 py-2 font-medium">입력</th>
              <th className="whitespace-nowrap px-3 py-2 font-medium">상태</th>
              <th className="whitespace-nowrap px-3 py-2 font-medium">녹음 길이</th>
              <th className="whitespace-nowrap px-3 py-2 font-medium">생성 시각</th>
            </tr>
          </thead>
          <tbody>
            {jobs.map((item) => (
              <tr
                key={item.job_id}
                onClick={() => handleRowClick(item.job_id)}
                className="cursor-pointer border-b border-slate-100 transition hover:bg-slate-50"
              >
                <td className="max-w-[240px] truncate px-3 py-3 font-medium text-slate-800">
                  {stripFileExtension(item.original_filename)}
                </td>
                <td className="whitespace-nowrap px-3 py-3 text-slate-600">
                  {SOURCE_TYPE_LABELS[item.source_type]}
                </td>
                <td className="whitespace-nowrap px-3 py-3">
                  <JobStatusBadge status={item.status} />
                </td>
                <td className="whitespace-nowrap px-3 py-3 text-slate-600">
                  {formatRecordingDuration(item.recording_duration_sec)}
                </td>
                <td className="whitespace-nowrap px-3 py-3 text-slate-500">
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
