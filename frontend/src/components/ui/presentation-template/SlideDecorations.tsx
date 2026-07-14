import PptAssetImage from "@/components/ui/presentation-template/PptAssetImage";
import { PPT_ASSETS, PPT_THEME } from "@/lib/presentation-template/theme";

type SlideDecorationsProps = {
  variant?: "title" | "default" | "section";
};

/** 슬라이드 장식 — CSS 도형 + 선택적 이미지 에셋 */
export default function SlideDecorations({ variant = "default" }: SlideDecorationsProps) {
  if (variant === "title") {
    return (
      <>
        <div
          className="pointer-events-none absolute -top-10 -right-10 h-40 w-40 rounded-full opacity-80"
          style={{ backgroundColor: PPT_THEME.oliveMuted }}
        />
        <div
          className="pointer-events-none absolute top-6 right-16 h-20 w-20 rounded-full opacity-60"
          style={{ backgroundColor: PPT_THEME.oliveLight }}
        />
        <PptAssetImage
          src={PPT_ASSETS.titleWatermark}
          alt=""
          className="pointer-events-none absolute top-8 right-20 w-40 opacity-90"
        />
        <PptAssetImage
          src={PPT_ASSETS.logo}
          alt="로고"
          className="pointer-events-none absolute top-6 left-8 h-10 w-auto"
        />
        <div
          className="pointer-events-none absolute top-0 left-0 h-full w-2"
          style={{ backgroundColor: PPT_THEME.olive }}
        />
      </>
    );
  }

  if (variant === "section") {
    return (
      <>
        <div
          className="pointer-events-none absolute top-14 left-0 h-10 w-1 rounded-r"
          style={{ backgroundColor: PPT_THEME.olive }}
        />
        <PptAssetImage
          src={PPT_ASSETS.logo}
          alt="로고"
          className="pointer-events-none absolute top-5 right-8 h-8 w-auto opacity-90"
        />
      </>
    );
  }

  return (
    <div
      className="pointer-events-none absolute top-14 left-0 h-10 w-1 rounded-r"
      style={{ backgroundColor: PPT_THEME.olive }}
    />
  );
}
