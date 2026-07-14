import { PPT_THEME } from "@/lib/presentation-template/theme";

type SectionBadgeProps = {
  number: string;
  title: string;
};

export default function SectionBadge({ number, title }: SectionBadgeProps) {
  return (
    <div className="mb-6 flex items-end gap-4">
      <span
        className="text-5xl leading-none font-light tracking-tight"
        style={{ color: PPT_THEME.olive }}
      >
        {number}
      </span>
      <h2
        className="pb-1 text-2xl font-semibold tracking-tight"
        style={{ color: PPT_THEME.gray900 }}
      >
        {title}
      </h2>
    </div>
  );
}
