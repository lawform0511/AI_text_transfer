/** 연녹색·회색 프로젝트 결과 보고서 템플릿 색상 (backend theme.json과 동기화) */
export const PPT_THEME = {
  olive: "#5F6F52",
  oliveDark: "#4A5640",
  oliveLight: "#8A9A7B",
  oliveMuted: "#E8EDE4",
  oliveBand: "#6B7B5C",
  gray900: "#2D2D2D",
  gray700: "#4A4A4A",
  gray500: "#6B7280",
  gray300: "#D1D5DB",
  gray100: "#F3F4F6",
  gray50: "#F9FAFB",
  white: "#FFFFFF",
} as const;

/** 웹 미리보기용 이미지 — frontend/public/presentation-assets/ 에 배치 */
export const PPT_ASSETS = {
  logo: "/presentation-assets/logo.png",
  titleWatermark: "/presentation-assets/title-watermark.png",
  tocSidebar: "/presentation-assets/toc-sidebar.png",
} as const;
