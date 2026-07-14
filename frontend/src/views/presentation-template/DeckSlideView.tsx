import PptAssetImage from "@/components/ui/presentation-template/PptAssetImage";
import SectionBadge from "@/components/ui/presentation-template/SectionBadge";
import SlideDecorations from "@/components/ui/presentation-template/SlideDecorations";
import SlideFrame from "@/components/ui/presentation-template/SlideFrame";
import type { DeckSlide } from "@/lib/presentation-template/types";
import { PPT_ASSETS, PPT_THEME } from "@/lib/presentation-template/theme";

type DeckSlideViewProps = {
  slide: DeckSlide;
  slideNumber: number;
  totalSlides: number;
};

export default function DeckSlideView({ slide, slideNumber, totalSlides }: DeckSlideViewProps) {
  switch (slide.kind) {
    case "title":
      return (
        <SlideFrame slideNumber={slideNumber} totalSlides={totalSlides}>
          <SlideDecorations variant="title" />
          <div className="relative flex h-full flex-col">
            <div
              className="flex flex-1 flex-col justify-center px-16"
              style={{ backgroundColor: PPT_THEME.gray50 }}
            >
              <p className="mb-3 text-sm tracking-[0.25em]" style={{ color: PPT_THEME.olive }}>
                {slide.badge}
              </p>
              <h1
                className="text-4xl leading-tight font-bold tracking-tight"
                style={{ color: PPT_THEME.gray900 }}
              >
                {slide.headline}
              </h1>
              <p className="mt-6 text-lg" style={{ color: PPT_THEME.gray700 }}>
                {slide.subtitle}
              </p>
            </div>
            <div
              className="flex items-center justify-between px-16 py-5"
              style={{ backgroundColor: PPT_THEME.olive }}
            >
              <span className="text-sm text-white/90">{slide.footerLeft}</span>
              <span className="text-sm font-medium text-white">{slide.footerRight}</span>
            </div>
          </div>
        </SlideFrame>
      );

    case "toc":
      return (
        <SlideFrame slideNumber={slideNumber} totalSlides={totalSlides}>
          <div className="flex h-full">
            <div
              className="relative flex w-[38%] flex-col justify-center px-10"
              style={{ backgroundColor: PPT_THEME.olive }}
            >
              <PptAssetImage
                src={PPT_ASSETS.tocSidebar}
                alt=""
                className="pointer-events-none absolute right-0 bottom-0 w-32 opacity-40"
              />
              <h2 className="text-3xl font-bold text-white">목차</h2>
              <p className="mt-2 text-sm text-white/70">CONTENTS</p>
            </div>
            <div className="flex flex-1 flex-col justify-center gap-1 px-10 py-6">
              {slide.items.map((item) => (
                <div
                  key={`${item.no}-${item.label}`}
                  className="flex items-center gap-4 border-b py-2"
                  style={{ borderColor: PPT_THEME.gray100 }}
                >
                  <span className="w-8 text-sm font-semibold" style={{ color: PPT_THEME.olive }}>
                    {item.no}
                  </span>
                  <span className="text-sm" style={{ color: PPT_THEME.gray700 }}>
                    {item.label}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </SlideFrame>
      );

    case "bullets":
      return (
        <SlideFrame slideNumber={slideNumber} totalSlides={totalSlides}>
          <SlideDecorations variant="section" />
          <div className="relative h-full px-12 py-10">
            <SectionBadge
              number={slide.number}
              title={slide.continued ? `${slide.title} (계속)` : slide.title}
            />
            {slide.quote ? (
              <p
                className="mb-5 border-l-4 py-1 pl-4 text-sm leading-relaxed italic"
                style={{ borderColor: PPT_THEME.olive, color: PPT_THEME.gray700 }}
              >
                {slide.quote}
              </p>
            ) : null}
            <ul className="space-y-2.5">
              {slide.items.map((item) => (
                <li
                  key={item}
                  className="flex gap-2 text-xs leading-relaxed"
                  style={{ color: PPT_THEME.gray700 }}
                >
                  <span style={{ color: PPT_THEME.olive }}>•</span>
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>
        </SlideFrame>
      );

    case "two_columns":
      return (
        <SlideFrame slideNumber={slideNumber} totalSlides={totalSlides}>
          <SlideDecorations variant="section" />
          <div className="relative h-full px-12 py-10">
            <SectionBadge number={slide.number} title={slide.title} />
            <div className="grid grid-cols-2 gap-5">
              {[
                { title: slide.leftTitle, items: slide.leftItems, accent: false },
                { title: slide.rightTitle, items: slide.rightItems, accent: true },
              ].map((col) => (
                <div
                  key={col.title}
                  className="rounded-sm border-t-4 p-4"
                  style={{
                    borderColor: col.accent ? PPT_THEME.olive : PPT_THEME.gray300,
                    backgroundColor: col.accent ? PPT_THEME.oliveMuted : PPT_THEME.gray50,
                  }}
                >
                  <h3
                    className="mb-3 text-sm font-bold"
                    style={{ color: col.accent ? PPT_THEME.oliveDark : PPT_THEME.gray700 }}
                  >
                    {col.title}
                  </h3>
                  <ul className="space-y-2">
                    {col.items.map((item) => (
                      <li
                        key={item}
                        className="text-[11px] leading-relaxed"
                        style={{ color: PPT_THEME.gray700 }}
                      >
                        {item}
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          </div>
        </SlideFrame>
      );

    case "scenarios":
      return (
        <SlideFrame slideNumber={slideNumber} totalSlides={totalSlides}>
          <SlideDecorations variant="section" />
          <div className="relative h-full px-12 py-10">
            <SectionBadge number={slide.number} title={slide.title} />
            <div className="grid grid-cols-3 gap-3">
              {slide.scenarios.map((scenario) => (
                <div
                  key={scenario.id}
                  className="rounded-sm border p-3"
                  style={{ borderColor: PPT_THEME.olive, backgroundColor: PPT_THEME.oliveMuted }}
                >
                  <p className="text-xs font-bold" style={{ color: PPT_THEME.oliveDark }}>
                    [{scenario.id}] {scenario.title}
                  </p>
                  <p className="mt-1 text-[10px]" style={{ color: PPT_THEME.gray500 }}>
                    신뢰도: {scenario.confidence}
                  </p>
                  {scenario.premise ? (
                    <p className="mt-2 text-[10px]" style={{ color: PPT_THEME.gray700 }}>
                      {scenario.premise}
                    </p>
                  ) : null}
                  {scenario.possible_outcome ? (
                    <p className="mt-1 text-[10px]" style={{ color: PPT_THEME.gray700 }}>
                      전개: {scenario.possible_outcome}
                    </p>
                  ) : null}
                  {scenario.risks ? (
                    <p className="mt-1 text-[10px]" style={{ color: PPT_THEME.gray700 }}>
                      리스크: {scenario.risks}
                    </p>
                  ) : null}
                </div>
              ))}
            </div>
          </div>
        </SlideFrame>
      );

    case "qa":
      return (
        <SlideFrame slideNumber={slideNumber} totalSlides={totalSlides}>
          <div
            className="flex h-full flex-col items-center justify-center"
            style={{ backgroundColor: PPT_THEME.gray50 }}
          >
            <SectionBadge number={slide.number} title="질문과 답변" />
            <p className="mb-6 text-sm" style={{ color: PPT_THEME.gray700 }}>
              질문에 대한 답변 시간을 마련하겠습니다.
            </p>
            <div className="flex items-center gap-6">
              <span className="text-7xl font-light" style={{ color: PPT_THEME.olive }}>
                Q
              </span>
              <span className="text-3xl font-light" style={{ color: PPT_THEME.gray300 }}>
                &
              </span>
              <span className="text-7xl font-light" style={{ color: PPT_THEME.oliveDark }}>
                A
              </span>
            </div>
          </div>
        </SlideFrame>
      );

    case "thanks":
      return (
        <SlideFrame slideNumber={slideNumber} totalSlides={totalSlides}>
          <div className="flex h-full flex-col">
            <div
              className="relative flex flex-1 flex-col items-center justify-center overflow-hidden"
              style={{ backgroundColor: PPT_THEME.olive }}
            >
              <div
                className="pointer-events-none absolute -right-8 -bottom-8 h-48 w-48 rounded-full opacity-30"
                style={{ backgroundColor: PPT_THEME.oliveLight }}
              />
              <p className="text-lg tracking-[0.3em] text-white/80">THANK YOU!</p>
              <h2 className="mt-4 text-5xl font-bold text-white">감사합니다</h2>
            </div>
            <div
              className="flex items-center justify-between px-16 py-5"
              style={{ backgroundColor: PPT_THEME.oliveDark }}
            >
              <span className="text-sm text-white/90">{slide.footerLeft}</span>
              <span className="text-sm font-medium text-white">{slide.footerRight}</span>
            </div>
          </div>
        </SlideFrame>
      );

    default:
      return null;
  }
}
