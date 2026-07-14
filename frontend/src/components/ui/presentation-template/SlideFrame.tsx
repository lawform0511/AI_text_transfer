import type { ReactNode } from "react";

import { PPT_THEME } from "@/lib/presentation-template/theme";

type SlideFrameProps = {
  children: ReactNode;
  slideNumber?: number;
  totalSlides?: number;
  className?: string;
};

/** 16:9 슬라이드 캔버스 — PDF 레이아웃 비율 유지 */
export default function SlideFrame({
  children,
  slideNumber,
  totalSlides,
  className = "",
}: SlideFrameProps) {
  return (
    <div
      className={`relative mx-auto aspect-video w-full max-w-5xl overflow-hidden rounded-sm bg-white shadow-xl ${className}`}
      style={{ fontFamily: '"Malgun Gothic", "맑은 고딕", sans-serif' }}
    >
      {children}

      {/* 하단 연녹 악센트 바 */}
      <div
        className="absolute right-0 bottom-0 left-0 h-1.5"
        style={{ backgroundColor: PPT_THEME.olive }}
      />

      {slideNumber != null && totalSlides != null ? (
        <div
          className="absolute right-5 bottom-3 text-xs tracking-wide"
          style={{ color: PPT_THEME.gray500 }}
        >
          {slideNumber} / {totalSlides}
        </div>
      ) : null}
    </div>
  );
}
