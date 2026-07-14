import type { PresentationDeck } from "@/lib/presentation-template/types";

/** PDF 샘플 기반 데모 덱 (Job 없이 템플릿 미리보기) */
export function getDemoPresentationDeck(): PresentationDeck {
  return {
    sourceLabel: "데모 · 프로젝트 결과 보고서 샘플",
    slides: [
      {
        kind: "title",
        badge: "PROJECT REPORT",
        headline: "프로젝트 결과 보고서",
        subtitle: "프로젝트명 : 성과 관리 체계 고도화 프로젝트",
        footerLeft: "2050.12.10",
        footerRight: "기획팀 이수정 대리",
      },
      {
        kind: "toc",
        items: [
          { no: "01", label: "프로젝트 개요" },
          { no: "02", label: "문제점 및 해결 방안" },
          { no: "03", label: "프로젝트 목표 달성도" },
          { no: "04", label: "주요 성과" },
          { no: "05", label: "프로젝트 진행 과정" },
          { no: "06", label: "예산 집행 현황" },
          { no: "07", label: "개선 사항 및 시사점" },
          { no: "08", label: "향후 로드맵" },
          { no: "09", label: "Q&A" },
        ],
      },
      {
        kind: "bullets",
        number: "01",
        title: "프로젝트 개요",
        items: [
          "추진 배경: 기존 인트라넷 속도 저하 및 모바일 미지원",
          "목표: 업무 효율성을 극대화한 차세대 그룹웨어 구축",
          "수행 범위: UI/UX 개편, 메신저·화상회의, 데이터 이관",
          "기간: 2050.01.01 ~ 2050.06.30 (6개월)",
        ],
      },
      {
        kind: "bullets",
        number: "03",
        title: "프로젝트 목표 달성도",
        quote:
          "전략 지표 최적화 및 자동화 시스템 구축을 통해 성과 관리의 객관성과 운영 효율을 획기적으로 개선하였습니다.",
        items: [
          "데이터 기반 평가 비중 85% (기존 45% 대비 40%P↑)",
          "평가 운영 소요 시간 40% 단축 (15일 → 9일)",
          "전사-부서 지표 연계율 98%",
          "사용자 만족도 92%",
        ],
      },
      {
        kind: "two_columns",
        number: "05",
        title: "문제점 및 해결 방안",
        leftTitle: "문제점",
        leftItems: [
          "초기 계획 대비 일부 단계에서 일정 지연 발생",
          "한정된 인력 및 자원으로 인해 특정 업무에 부담 집중",
          "업무 진행 현황에 대한 인식 차이 발생",
        ],
        rightTitle: "해결 방안",
        rightItems: [
          "주요 단계별 세부 일정 재조정 및 우선순위 재설정",
          "업무 역할 및 책임(R&R) 재정의",
          "정기 회의 및 공유 자료 표준화 운영",
        ],
      },
      {
        kind: "scenarios",
        number: "08",
        title: "향후 로드맵",
        scenarios: [
          {
            id: "1",
            title: "안정화",
            confidence: "단기",
            possible_outcome: "시스템 초기 오류 밀착 지원",
            premise: "종료 후 ~ 3개월",
          },
          {
            id: "2",
            title: "내재화",
            confidence: "중기",
            possible_outcome: "코칭 역량 강화 워크숍",
            premise: "종료 후 ~ 6개월",
          },
          {
            id: "3",
            title: "지능화",
            confidence: "장기",
            possible_outcome: "AI 기반 성과 예측 모델 검토",
            premise: "내년 이후",
          },
        ],
      },
      { kind: "qa", number: "09" },
      {
        kind: "thanks",
        footerLeft: "2050.12.10",
        footerRight: "기획팀 이수정 대리",
      },
    ],
  };
}
