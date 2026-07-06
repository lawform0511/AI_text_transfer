import type { Job } from "./types";

function formatList(items: string[] | null | undefined, emptyText: string): string {
  if (!items || items.length === 0) {
    return emptyText;
  }

  return items.map((item) => `- ${item}`).join("\n");
}

export function getPreviewText(sectionId: string, job: Job | null): string {
  if (!job) {
    return "아직 결과가 없습니다.";
  }

  switch (sectionId) {
    case "dialogue":
      return job.dialogue || "화자 구분 결과가 아직 없습니다.";
    case "fullText":
      return job.transcript || "텍스트 변환 중이거나 아직 결과가 없습니다.";
    case "summary":
      return job.summary || "GPT 요약 결과가 아직 없습니다.";
    case "decisions":
      return formatList(job.decisions, "추출된 결정사항이 없습니다.");
    case "tasks":
      return formatList(job.tasks, "추출된 할 일이 없습니다.");
    case "assignees":
      return formatList(job.assignees, "추출된 담당자 정보가 없습니다.");
    default:
      return "아직 결과가 없습니다.";
  }
}

export function sectionHasContent(sectionId: string, job: Job): boolean {
  switch (sectionId) {
    case "dialogue":
      return !!job.dialogue;
    case "fullText":
      return !!job.transcript;
    case "summary":
      return !!job.summary;
    case "decisions":
      return job.decisions.length > 0;
    case "tasks":
      return job.tasks.length > 0;
    case "assignees":
      return job.assignees.length > 0;
    default:
      return false;
  }
}
