import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";

import AppNav from "@/components/AppNav";

import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "AI_text_transfer",
  description: "음성 파일을 텍스트로 변환하고 요약·문서 생성까지 처리하는 웹 서비스",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="ko"
      className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}
    >
      <body className="min-h-full flex flex-col bg-slate-100">
        <AppNav />
        {children}
      </body>
    </html>
  );
}
