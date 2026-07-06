import { NextRequest } from "next/server";

import { proxyToBackend } from "@/lib/proxy-request";

export const dynamic = "force-dynamic";

export async function GET(request: NextRequest) {
  return proxyToBackend(request, "/health");
}
