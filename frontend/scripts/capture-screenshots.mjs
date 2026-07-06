/**
 * 포트폴리오용 화면 캡처 (Playwright + 시스템 Edge — Chromium 별도 설치 불필요)
 * 실행: cd frontend && npm run screenshots
 */
import { mkdir } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const OUT_DIR = path.resolve(__dirname, "../../docs/screenshots");
const BASE_URL = process.env.SCREENSHOT_BASE_URL || "http://localhost:3000";
const VIEWPORT = { width: 1440, height: 900 };

async function gotoAndWait(page, url) {
  await page.goto(url, { waitUntil: "load", timeout: 30_000 });
  await page.waitForTimeout(3_000);
}

async function main() {
  await mkdir(OUT_DIR, { recursive: true });

  const browser = await chromium.launch({ channel: "msedge", headless: true });
  const page = await browser.newPage({ viewport: VIEWPORT });

  await gotoAndWait(page, `${BASE_URL}/`);
  await page.screenshot({
    path: path.join(OUT_DIR, "01-home-full.png"),
    fullPage: true,
  });

  await page.locator("h2", { hasText: "1. 음성 파일 선택" }).scrollIntoViewIfNeeded();
  await page.screenshot({
    path: path.join(OUT_DIR, "02-home-upload-section.png"),
  });

  await gotoAndWait(page, `${BASE_URL}/jobs`);
  await page.waitForTimeout(9_000);
  await page.screenshot({
    path: path.join(OUT_DIR, "03-jobs-list.png"),
    fullPage: true,
  });

  const firstRow = page.locator("tbody tr").first();
  if ((await firstRow.count()) > 0) {
    await firstRow.click();
    await page.waitForURL(/\/jobs\//, { timeout: 10_000 });
    await page.waitForTimeout(2_000);
    await page.screenshot({
      path: path.join(OUT_DIR, "04-job-detail-full.png"),
      fullPage: true,
    });
    await page.locator("h2", { hasText: "결과 미리보기" }).scrollIntoViewIfNeeded();
    await page.screenshot({
      path: path.join(OUT_DIR, "05-job-detail-preview.png"),
    });
  }

  await browser.close();
  console.log(`Saved to ${OUT_DIR}`);
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
