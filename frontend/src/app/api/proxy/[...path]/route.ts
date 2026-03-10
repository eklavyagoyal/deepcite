import { NextRequest } from "next/server";

function backendCandidates(): string[] {
  const values = [
    process.env.INTERNAL_API_BASE_URL,
    process.env.NEXT_PUBLIC_API_BASE_URL,
    "http://backend:8000",
    "http://127.0.0.1:8000",
    "http://localhost:8000",
  ];

  return [...new Set(values.filter((value): value is string => Boolean(value)).map((value) => value.replace(/\/$/, "")))];
}

async function forward(request: NextRequest, path: string[]): Promise<Response> {
  const body =
    request.method === "GET" || request.method === "HEAD" ? undefined : await request.arrayBuffer();
  const headers = new Headers(request.headers);
  headers.delete("host");
  headers.delete("connection");
  headers.delete("content-length");

  const suffix = path.join("/");
  const search = request.nextUrl.search;
  let lastError: Error | null = null;

  for (const base of backendCandidates()) {
    const target = `${base}/${suffix}${search}`;
    try {
      const response = await fetch(target, {
        method: request.method,
        headers,
        body,
        redirect: "manual",
      });
      const responseHeaders = new Headers(response.headers);
      responseHeaders.delete("content-encoding");
      responseHeaders.delete("content-length");
      return new Response(response.body, {
        status: response.status,
        statusText: response.statusText,
        headers: responseHeaders,
      });
    } catch (error) {
      lastError = error instanceof Error ? error : new Error("Unknown proxy error.");
    }
  }

  return Response.json(
    {
      detail: lastError?.message ?? "DeepCite proxy could not reach the backend service.",
    },
    { status: 502 },
  );
}

async function handle(request: NextRequest, context: { params: Promise<{ path: string[] }> }): Promise<Response> {
  const { path } = await context.params;
  return forward(request, path);
}

export const dynamic = "force-dynamic";

export const GET = handle;
export const POST = handle;
export const PUT = handle;
export const PATCH = handle;
export const DELETE = handle;
export const OPTIONS = handle;
