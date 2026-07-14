import type { Job, LegalDisputeIntake } from "@/lib/types";
import type { DeckSlide, PresentationDeck, TocItem } from "@/lib/presentation-template/types";

const SUMMARY_LABELS: Record<string, string> = {
  basic: "기본 요약",
  meeting: "회의록",
  decision: "결정사항/할일 정리",
  presentation: "발표자료 개요",
  legal_scenario: "법률 시나리오(추측) 초안",
};

function todayLabel(): string {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, "0");
  const d = String(now.getDate()).padStart(2, "0");
  return `${y}.${m}.${d}`;
}

function chunk<T>(items: T[], size: number): T[][] {
  if (!items.length) return [];
  const result: T[][] = [];
  for (let i = 0; i < items.length; i += size) {
    result.push(items.slice(i, i + size));
  }
  return result;
}

function intakeLines(intake: LegalDisputeIntake): string[] {
  const lines: string[] = [];
  const fields: [string, string | undefined][] = [
    ["사건명", intake.matter_title],
    ["의뢰인", intake.client_name_and_status],
    ["상대방", intake.opponent_name_and_status],
    ["관련 회사·현장", intake.related_company_or_site],
    ["분쟁 시작", intake.dispute_start_timing],
    ["핵심 원인", intake.dispute_core_cause],
    ["진행 중 사건", intake.ongoing_civil_or_criminal_cases],
    ["의뢰인 희망 조치", intake.client_desired_outcome],
  ];
  for (const [label, value] of fields) {
    if (value?.trim()) lines.push(`${label}: ${value}`);
  }
  for (const record of intake.case_numbers_and_results ?? []) {
    lines.push(
      `[${record.case_kind || "사건"}] ${record.case_number || "-"} — ${record.result_or_status || "-"}`,
    );
  }
  const listFields: [string, string[] | undefined][] = [
    ["문제 행위", intake.opponent_problematic_conduct],
    ["확보 증거", intake.secured_evidence],
    ["부족 자료", intake.missing_materials],
    ["긴급 검토", intake.urgent_review_items],
  ];
  for (const [label, items] of listFields) {
    for (const item of items ?? []) {
      if (item.trim()) lines.push(`${label}: ${item}`);
    }
  }
  return lines;
}

function pushBullets(
  slides: DeckSlide[],
  toc: TocItem[],
  number: string,
  label: string,
  title: string,
  items: string[],
) {
  if (!items.length) return;
  toc.push({ no: number, label });
  const chunks = chunk(items, 5);
  chunks.forEach((part, index) => {
    slides.push({
      kind: "bullets",
      number,
      title,
      items: part,
      continued: index > 0,
    });
  });
}

export function mapJobToPresentationDeck(job: Job): PresentationDeck {
  const footerDate = todayLabel();
  const footerAuthor = job.summary_model ?? "AI_text_transfer";
  const label = SUMMARY_LABELS[job.summary_type ?? "basic"] ?? "보고서";

  if (job.summary_type === "legal_scenario" && job.legal_scenario) {
    const legal = job.legal_scenario;
    const overview = legal.overview;
    const intake = legal.dispute_intake;
    const matter =
      intake?.matter_title?.trim() ||
      legal.document_header?.matter_title?.trim() ||
      overview.topic?.trim() ||
      job.original_filename ||
      "사건";

    const toc: TocItem[] = [];
    const contentSlides: DeckSlide[] = [];

    const disclaimerItems = [
      legal.disclaimer || "본 문서는 AI 생성 초안이며 법률 자문이 아닙니다.",
      ...(legal.accuracy_warnings ?? []),
    ].filter(Boolean);
    pushBullets(contentSlides, toc, "01", "면책·검토", "면책·정확성 검토", disclaimerItems);

    if (intake) {
      const lines = intakeLines(intake);
      pushBullets(contentSlides, toc, "02", "분쟁 접수 카드", "분쟁 사건 접수 카드", lines);
    }

    const overviewLines: string[] = [];
    if (overview.topic) overviewLines.push(`주제: ${overview.topic}`);
    if (overview.consultation_context) overviewLines.push(`맥락: ${overview.consultation_context}`);
    for (const person of overview.participants ?? []) {
      overviewLines.push(`${person.role}: ${person.name_or_description}`);
    }
    pushBullets(contentSlides, toc, "03", "사건·상담 개요", "사건/상담 개요", overviewLines);

    const timelineLines = (legal.factual_timeline ?? []).map((row) => {
      let line = `[${row.certainty}] ${row.date_or_period} — ${row.description}`;
      if (row.evidence_quote) line += ` (근거: "${row.evidence_quote}")`;
      return line;
    });
    pushBullets(contentSlides, toc, "04", "사실관계 타임라인", "사실관계 타임라인", timelineLines);

    const factLines = (legal.confirmed_facts ?? []).map((fact) => {
      let line = fact.statement;
      if (fact.evidence_quote) line += ` (근거: "${fact.evidence_quote}")`;
      return line;
    });
    pushBullets(contentSlides, toc, "05", "확인된 사실", "확인된 사실관계", factLines);

    const claimLines = (legal.claims_and_positions ?? []).map((claim) => {
      let line = `${claim.party} — ${claim.position}`;
      if (claim.evidence_quote) line += ` (근거: "${claim.evidence_quote}")`;
      return line;
    });
    pushBullets(contentSlides, toc, "06", "주장·입장", "주장·입장", claimLines);

    const disputedLines = (legal.disputed_or_unverified ?? []).map(
      (item) => `${item.statement} (${item.reason})`,
    );
    pushBullets(contentSlides, toc, "07", "미확인·분쟁", "미확인·분쟁 사항", disputedLines);

    pushBullets(contentSlides, toc, "08", "법적 쟁점", "법적 쟁점", legal.legal_issues ?? []);

    if ((legal.scenarios ?? []).length) {
      toc.push({ no: "09", label: "가능 시나리오" });
      contentSlides.push({
        kind: "scenarios",
        number: "09",
        title: "가능 시나리오 (추측)",
        scenarios: (legal.scenarios ?? []).slice(0, 3).map((s) => ({
          id: s.id,
          title: s.title,
          confidence: s.confidence,
          premise: s.premise,
          possible_outcome: s.possible_outcome,
          risks: s.risks,
        })),
      });
    }

    const followLines = [
      ...(legal.risks_and_cautions ?? []),
      ...(legal.questions_to_confirm ?? []),
      ...(legal.follow_up_tasks ?? []),
    ];
    pushBullets(contentSlides, toc, "10", "리스크·후속", "리스크·질문·후속 조치", followLines);

    if (job.summary?.trim()) {
      pushBullets(contentSlides, toc, "11", "요약", "요약", [job.summary]);
    }

    toc.push({ no: "12", label: "Q&A" });

    return {
      sourceLabel: `Job ${job.job_id.slice(0, 8)} · legal_scenario`,
      slides: [
        {
          kind: "title",
          badge: "CASE REPORT",
          headline: label,
          subtitle: `사건명: ${matter}`,
          footerLeft: footerDate,
          footerRight: job.original_filename ?? "AI_text_transfer",
        },
        { kind: "toc", items: toc },
        ...contentSlides,
        { kind: "qa", number: "12" },
        { kind: "thanks", footerLeft: footerDate, footerRight: footerAuthor },
      ],
    };
  }

  const toc: TocItem[] = [
    { no: "01", label: "요약" },
    { no: "02", label: "결정사항" },
    { no: "03", label: "할 일" },
    { no: "04", label: "담당자" },
    { no: "05", label: "Q&A" },
  ];

  return {
    sourceLabel: `Job ${job.job_id.slice(0, 8)} · ${job.summary_type ?? "basic"}`,
    slides: [
      {
        kind: "title",
        badge: "SUMMARY REPORT",
        headline: label,
        subtitle: `원본: ${job.original_filename ?? "-"}`,
        footerLeft: footerDate,
        footerRight: footerAuthor,
      },
      { kind: "toc", items: toc },
      {
        kind: "bullets",
        number: "01",
        title: "요약",
        items: [job.summary || "요약 결과가 없습니다."],
      },
      {
        kind: "bullets",
        number: "02",
        title: "결정사항",
        items: job.decisions?.length ? job.decisions : ["결정사항이 없습니다."],
      },
      {
        kind: "bullets",
        number: "03",
        title: "할 일",
        items: job.tasks?.length ? job.tasks : ["할 일이 없습니다."],
      },
      {
        kind: "bullets",
        number: "04",
        title: "담당자",
        items: job.assignees?.length ? job.assignees : ["담당자 정보가 없습니다."],
      },
      { kind: "qa", number: "05" },
      { kind: "thanks", footerLeft: footerDate, footerRight: footerAuthor },
    ],
  };
}
