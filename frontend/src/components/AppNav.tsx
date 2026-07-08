"use client";

import Image from "next/image";
import Link from "next/link";
import { usePathname } from "next/navigation";

const NAV_ITEMS = [
  { href: "/", label: "변환하기" },
  { href: "/sessions", label: "세션 녹음" },
  { href: "/results", label: "받은 결과" },
  { href: "/jobs", label: "작업 이력" },
] as const;


export default function AppNav() {
  const pathname = usePathname();

  return (
    <nav className="border-b border-slate-200 bg-white">
      <div className="mx-auto max-w-7xl px-4 py-3 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between gap-3 max-[450px]:flex-col max-[450px]:items-stretch">
          <Link
            href="/"
            className="flex shrink-0 items-center gap-2 text-xl font-bold text-[#072348] max-[645px]:flex-col max-[645px]:gap-1 max-[450px]:flex-row max-[450px]:justify-center max-[450px]:gap-2"
          >
            <Image
              src="/logo.svg"
              alt="AI_text_transfer 로고"
              width={80}
              height={80}
              className="h-20 w-20 max-[450px]:h-12 max-[450px]:w-12"
            />
            AI Text
          </Link>

          <div className="flex items-center gap-1 max-[450px]:-mx-1 max-[450px]:w-[calc(100%+0.5rem)] max-[450px]:overflow-x-auto max-[450px]:pb-0.5 [scrollbar-width:none] max-[450px]:[-ms-overflow-style:none] max-[450px]:[&::-webkit-scrollbar]:hidden">
            {NAV_ITEMS.map((item) => {
              const isActive =
                item.href === "/"
                  ? pathname === "/"
                  : pathname.startsWith(item.href);

              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`shrink-0 whitespace-nowrap rounded-lg px-3 py-1.5 text-sm font-medium transition max-[450px]:px-2.5 max-[450px]:py-1 max-[450px]:text-xs ${
                    isActive
                      ? "bg-blue-50 text-blue-700"
                      : "text-slate-600 hover:bg-slate-50 hover:text-slate-900"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
          </div>
        </div>
      </div>
    </nav>
  );
}
