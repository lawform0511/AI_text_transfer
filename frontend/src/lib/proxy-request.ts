import { NextRequest } from "next/server";

import { getBackendUrl } from "./backend-url";

export async function proxyToBackend(
  request: NextRequest,
  backendPath: string,
): Promise<Response> {
  const backend = getBackendUrl();
  const normalizedPath = backendPath.startsWith("/")
    ? backendPath
    : `/${backendPath}`;
  const target = `${backend}${normalizedPath}${request.nextUrl.search}`;

  const hasBody = !["GET", "HEAD"].includes(request.method);

  const headers = new Headers(request.headers);
  headers.delete("host");
  headers.delete("connection");
  if (hasBody) {
    headers.delete("content-length");
  }

  try {
    const response = await fetch(target, {
      method: request.method,
      headers,
      body: hasBody ? request.body : undefined,
      duplex: hasBody ? "half" : undefined,
      cache: "no-store",
    } as RequestInit);

    return new Response(response.body, {
      status: response.status,
      statusText: response.statusText,
      headers: response.headers,
    });
  } catch (error) {
    const message =
      error instanceof Error ? error.message : "backend 연결 실패";
    return Response.json(
      {
        detail: `BACKEND_URL(${backend}) 연결 실패: ${message}`,
      },
      { status: 502 },
    );
  }
}
