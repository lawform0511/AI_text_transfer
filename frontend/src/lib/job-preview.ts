import {
  LEGAL_DISCLAIMER,
  LEGAL_PREVIEW_SECTIONS,
  PREVIEW_SECTIONS,
} from "./constants";
import type { Job, LegalScenario } from "./types";

function formatList(items: string[] | null | undefined, emptyText: string): string {
  if (!items || items.length === 0) {
    return emptyText;
  }

  return items.map((item) => `- ${item}`).join("\n");
}

function formatLegalOverview(legal: LegalScenario): string {
  const lines = [
    `주제: ${legal.overview.topic || "-"}`,
    `맥락: ${legal.overview.consultation_context || "-"}`,
  ];

  if (legal.overview.participants.length > 0) {
    lines.push("");
    lines.push("참여자:");
    for (const person of legal.overview.participants) {
      lines.push(`- ${person.role}: ${person.name_or_description}`);
    }
  }

  return lines.join("\n");
}

function formatLegalFacts(legal: LegalScenario): string {
  if (legal.confirmed_facts.length === 0) {
    return "전사에서 확인 가능한 사실을 추출하지 못했습니다.";
  }

  return legal.confirmed_facts
    .map(
      (fact) =>
        `- ${fact.statement}\n  └ 근거 인용: "${fact.evidence_quote}"`,
    )
    .join("\n\n");
}

function formatLegalHeader(legal: LegalScenario): string {
  const header = legal.document_header;
  if (!header) return "문서 헤더 정보 없음";
  return [
    `사건명: ${header.matter_title || "-"}`,
    `상담 유형: ${header.consultation_type || "-"}`,
    `기록 일시(힌트): ${header.recorded_at_hint || "-"}`,
  ].join("\n");
}

function formatLegalIntake(legal: LegalScenario): string {
  const intake = legal.dispute_intake;
  if (!intake) return "분쟁 사건 접수 카드가 없습니다.";

  const lines = [
    `사건명: ${intake.matter_title || "-"}`,
    `의뢰인 성명 및 지위: ${intake.client_name_and_status || "-"}`,
    `상대방 성명 및 지위: ${intake.opponent_name_and_status || "-"}`,
    `관련 회사 또는 현장: ${intake.related_company_or_site || "-"}`,
    `분쟁의 시작 시점: ${intake.dispute_start_timing || "-"}`,
    `분쟁의 핵심 원인: ${intake.dispute_core_cause || "-"}`,
    `현재 진행 중인 민사소송 또는 형사사건: ${intake.ongoing_civil_or_criminal_cases || "-"}`,
  ];

  const caseRecords = intake.case_numbers_and_results ?? [];
  if (caseRecords.length > 0) {
    lines.push("", "각 사건의 사건번호 및 결과:");
    for (const record of caseRecords) {
      lines.push(
        `- [${record.case_kind}] ${record.case_number} — ${record.result_or_status || "결과·진행상태 미상"}`,
      );
    }
  } else {
    lines.push("", "각 사건의 사건번호 및 결과: -");
  }

  lines.push(
    "",
    `상대방의 문제 행위:\n${formatList(intake.opponent_problematic_conduct, "-")}`,
    "",
    `확보된 증거:\n${formatList(intake.secured_evidence, "-")}`,
    "",
    `아직 부족한 자료:\n${formatList(intake.missing_materials, "-")}`,
    "",
    `고객이 원하는 최종 조치: ${intake.client_desired_outcome || "-"}`,
    "",
    `긴급하게 검토해야 할 사항:\n${formatList(intake.urgent_review_items, "-")}`,
  );

  return lines.join("\n");
}

function formatLegalTimeline(legal: LegalScenario): string {
  const rows = legal.factual_timeline ?? [];
  if (rows.length === 0) return "타임라인 항목 없음";
  return rows
    .map(
      (row) =>
        `- [${row.certainty}] ${row.date_or_period}: ${row.description}` +
        (row.evidence_quote ? `\n  └ "${row.evidence_quote}"` : ""),
    )
    .join("\n\n");
}

function formatLegalClaims(legal: LegalScenario): string {
  const rows = legal.claims_and_positions ?? [];
  if (rows.length === 0) return "주장·입장 항목 없음";
  return rows
    .map(
      (row) =>
        `- ${row.party}: ${row.position}\n  └ "${row.evidence_quote}"` +
        (row.note ? `\n  (${row.note})` : ""),
    )
    .join("\n\n");
}

function formatLegalDisputed(legal: LegalScenario): string {
  const rows = legal.disputed_or_unverified ?? [];
  if (rows.length === 0) return "미확인·분쟁 항목 없음";
  return rows.map((row) => `- ${row.statement} (${row.reason})`).join("\n");
}

function formatLegalScenarios(legal: LegalScenario): string {
  if (legal.scenarios.length === 0) {
    return "가능 시나리오가 없습니다.";
  }

  return legal.scenarios
    .map((scenario) => {
      const lines = [
        `[${scenario.id}] ${scenario.title} (신뢰도: ${scenario.confidence})`,
        `전제: ${scenario.premise || "-"}`,
      ];
      if (scenario.legal_considerations) {
        lines.push(`검토 영역: ${scenario.legal_considerations}`);
      }
      lines.push(`가능 결과: ${scenario.possible_outcome || "-"}`);
      if (scenario.procedural_next_steps) {
        lines.push(`절차적 후속: ${scenario.procedural_next_steps}`);
      }
      lines.push(`리스크: ${scenario.risks || "-"}`);
      lines.push(`근거: ${scenario.evidence_basis || "-"}`);
      return lines.join("\n");
    })
    .join("\n\n");
}

export function isLegalScenarioJob(job: Job | null): boolean {
  return job?.summary_type === "legal_scenario" && !!job.legal_scenario;
}

export function getPreviewSections(job: Job | null) {
  return isLegalScenarioJob(job) ? LEGAL_PREVIEW_SECTIONS : PREVIEW_SECTIONS;
}

export function getPreviewText(sectionId: string, job: Job | null): string {
  if (!job) {
    return "아직 결과가 없습니다.";
  }

  const legal = job.legal_scenario;

  if (legal) {
    switch (sectionId) {
      case "legalDisclaimer":
        return legal.disclaimer || LEGAL_DISCLAIMER;
      case "legalWarnings":
        return formatList(
          legal.accuracy_warnings,
          "자동 검증 경고가 없습니다.",
        );
      case "legalHeader":
        return formatLegalHeader(legal);
      case "legalIntake":
        return formatLegalIntake(legal);
      case "legalOverview":
        return formatLegalOverview(legal);
      case "legalTimeline":
        return formatLegalTimeline(legal);
      case "legalFacts":
        return formatLegalFacts(legal);
      case "legalClaims":
        return formatLegalClaims(legal);
      case "legalDisputed":
        return formatLegalDisputed(legal);
      case "legalIssues":
        return formatList(legal.legal_issues, "법적 쟁점이 없습니다.");
      case "legalScenarios":
        return formatLegalScenarios(legal);
      case "legalRisks":
        return formatList(legal.risks_and_cautions, "리스크·주의 항목이 없습니다.");
      case "legalQuestions":
        return formatList(legal.questions_to_confirm, "추가 확인 질문이 없습니다.");
      case "legalTasks":
        return formatList(legal.follow_up_tasks, "후속 조치가 없습니다.");
      case "legalDocuments":
        return formatList(legal.required_documents, "필요 자료 항목이 없습니다.");
      default:
        break;
    }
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
  const legal = job.legal_scenario;

  if (legal) {
    switch (sectionId) {
      case "legalDisclaimer":
        return true;
      case "legalWarnings":
        return legal.accuracy_warnings.length > 0;
      case "legalHeader":
        return !!(
          legal.document_header?.matter_title ||
          legal.document_header?.consultation_type ||
          legal.document_header?.recorded_at_hint
        );
      case "legalIntake":
        return !!(
          legal.dispute_intake?.matter_title ||
          legal.dispute_intake?.client_name_and_status ||
          legal.dispute_intake?.opponent_name_and_status ||
          legal.dispute_intake?.related_company_or_site ||
          legal.dispute_intake?.dispute_start_timing ||
          legal.dispute_intake?.dispute_core_cause ||
          legal.dispute_intake?.ongoing_civil_or_criminal_cases ||
          legal.dispute_intake?.client_desired_outcome ||
          (legal.dispute_intake?.case_numbers_and_results?.length ?? 0) > 0 ||
          (legal.dispute_intake?.opponent_problematic_conduct?.length ?? 0) > 0 ||
          (legal.dispute_intake?.secured_evidence?.length ?? 0) > 0 ||
          (legal.dispute_intake?.missing_materials?.length ?? 0) > 0 ||
          (legal.dispute_intake?.urgent_review_items?.length ?? 0) > 0
        );
      case "legalOverview":
        return !!(
          legal.overview.topic ||
          legal.overview.consultation_context ||
          legal.overview.participants.length > 0
        );
      case "legalFacts":
        return legal.confirmed_facts.length > 0;
      case "legalTimeline":
        return (legal.factual_timeline?.length ?? 0) > 0;
      case "legalClaims":
        return (legal.claims_and_positions?.length ?? 0) > 0;
      case "legalDisputed":
        return (legal.disputed_or_unverified?.length ?? 0) > 0;
      case "legalIssues":
        return legal.legal_issues.length > 0;
      case "legalScenarios":
        return legal.scenarios.length > 0;
      case "legalRisks":
        return legal.risks_and_cautions.length > 0;
      case "legalQuestions":
        return legal.questions_to_confirm.length > 0;
      case "legalTasks":
        return legal.follow_up_tasks.length > 0;
      case "legalDocuments":
        return (legal.required_documents?.length ?? 0) > 0;
      default:
        break;
    }
  }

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

export function getPreviewSectionClassName(sectionId: string): string {
  if (sectionId === "legalDisclaimer" || sectionId === "legalWarnings") {
    return "border-amber-300 bg-amber-50";
  }
  if (sectionId === "legalScenarios") {
    return "border-violet-200 bg-violet-50";
  }
  if (sectionId === "legalIntake") {
    return "border-sky-200 bg-sky-50";
  }
  if (sectionId === "legalFacts") {
    return "border-emerald-200 bg-emerald-50";
  }
  return "border-slate-200 bg-slate-50";
}
