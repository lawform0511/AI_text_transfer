export type TocItem = { no: string; label: string };

export type ScenarioCard = {
  id: string;
  title: string;
  confidence: string;
  premise?: string;
  possible_outcome?: string;
  risks?: string;
};

export type DeckSlide =
  | {
      kind: "title";
      badge: string;
      headline: string;
      subtitle: string;
      footerLeft: string;
      footerRight: string;
    }
  | { kind: "toc"; items: TocItem[] }
  | {
      kind: "bullets";
      number: string;
      title: string;
      items: string[];
      quote?: string;
      continued?: boolean;
    }
  | {
      kind: "two_columns";
      number: string;
      title: string;
      leftTitle: string;
      leftItems: string[];
      rightTitle: string;
      rightItems: string[];
    }
  | {
      kind: "scenarios";
      number: string;
      title: string;
      scenarios: ScenarioCard[];
    }
  | { kind: "qa"; number: string }
  | { kind: "thanks"; footerLeft: string; footerRight: string };

export type PresentationDeck = {
  slides: DeckSlide[];
  sourceLabel: string;
};
