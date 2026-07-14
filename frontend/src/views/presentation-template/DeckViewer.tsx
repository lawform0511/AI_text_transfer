"use client";

import { useCallback, useEffect, useState } from "react";

import DeckSlideView from "@/views/presentation-template/DeckSlideView";
import type { PresentationDeck } from "@/lib/presentation-template/types";
import { PPT_THEME } from "@/lib/presentation-template/theme";

type DeckViewerProps = {
  deck: PresentationDeck;
  title: string;
  subtitle?: string;
  downloadUrl?: string;
};

export default function DeckViewer({ deck, title, subtitle, downloadUrl }: DeckViewerProps) {
  const [index, setIndex] = useState(0);
  const total = deck.slides.length;

  const goPrev = useCallback(() => {
    setIndex((current) => Math.max(0, current - 1));
  }, []);

  const goNext = useCallback(() => {
    setIndex((current) => Math.min(total - 1, current + 1));
  }, [total]);

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "ArrowLeft") goPrev();
      if (event.key === "ArrowRight") goNext();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [goPrev, goNext]);

  return (
    <main className="min-h-0 flex-1 px-4 py-8" style={{ backgroundColor: PPT_THEME.gray100 }}>
      <div className="mx-auto max-w-5xl">
        <header className="mb-6 flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="text-xs font-semibold tracking-widest" style={{ color: PPT_THEME.olive }}>
              PPT PREVIEW
            </p>
            <h1 className="mt-1 text-xl font-bold" style={{ color: PPT_THEME.gray900 }}>
              {title}
            </h1>
            {subtitle ? (
              <p className="mt-1 text-sm" style={{ color: PPT_THEME.gray500 }}>
                {subtitle}
              </p>
            ) : null}
            <p className="mt-1 text-xs" style={{ color: PPT_THEME.gray500 }}>
              {deck.sourceLabel} · 슬라이드 {total}장
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {downloadUrl ? (
              <a
                href={downloadUrl}
                className="rounded px-4 py-2 text-sm font-medium text-white"
                style={{ backgroundColor: PPT_THEME.oliveDark }}
              >
                PPTX 다운로드
              </a>
            ) : null}
            <button
              type="button"
              onClick={goPrev}
              disabled={index === 0}
              className="rounded border px-4 py-2 text-sm font-medium transition disabled:opacity-40"
              style={{
                borderColor: PPT_THEME.olive,
                color: PPT_THEME.oliveDark,
                backgroundColor: PPT_THEME.white,
              }}
            >
              이전
            </button>
            <span className="min-w-16 text-center text-sm" style={{ color: PPT_THEME.gray700 }}>
              {index + 1} / {total}
            </span>
            <button
              type="button"
              onClick={goNext}
              disabled={index === total - 1}
              className="rounded px-4 py-2 text-sm font-medium text-white transition disabled:opacity-40"
              style={{ backgroundColor: PPT_THEME.olive }}
            >
              다음
            </button>
          </div>
        </header>

        <DeckSlideView
          slide={deck.slides[index]}
          slideNumber={index + 1}
          totalSlides={total}
        />

        <div className="mt-4 flex justify-center gap-1.5">
          {deck.slides.map((_, slideIndex) => (
            <button
              key={slideIndex}
              type="button"
              aria-label={`슬라이드 ${slideIndex + 1}`}
              onClick={() => setIndex(slideIndex)}
              className="h-2 rounded-full transition-all"
              style={{
                width: slideIndex === index ? "1.5rem" : "0.5rem",
                backgroundColor: slideIndex === index ? PPT_THEME.olive : PPT_THEME.gray300,
              }}
            />
          ))}
        </div>

        <p className="mt-6 text-center text-xs" style={{ color: PPT_THEME.gray500 }}>
          디자인 커스터: backend/storage/assets/pptx/theme.json · frontend/public/presentation-assets/
        </p>
      </div>
    </main>
  );
}
