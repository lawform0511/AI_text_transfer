import DeckViewer from "@/views/presentation-template/DeckViewer";
import { getDemoPresentationDeck } from "@/lib/presentation-template/demo-deck";

export default function PresentationTemplatePage() {
  const deck = getDemoPresentationDeck();
  return (
    <DeckViewer
      deck={deck}
      title="연녹색·회색 프로젝트 결과 보고서"
      subtitle="PDF 레이아웃 기반 · Tailwind · AI 미사용"
    />
  );
}
