import { cookies } from "next/headers";
import { NextRequest, NextResponse } from "next/server";

type RouteContext = { params: Promise<{ path: string[] }> };

async function proxy(request: NextRequest, context: RouteContext) {
  const cookieJar = await cookies();
  const token = cookieJar.get("millos_access")?.value;
  const millId = cookieJar.get("millos_mill")?.value;
  if (!token) return NextResponse.json({ error: "Sign in required." }, { status: 401 });
  const { path } = await context.params;
  const safePath = path.map((part) => encodeURIComponent(part)).join("/");
  const target = new URL(`/api/v1/${safePath}${request.nextUrl.search}`, process.env.MILLOS_API_URL ?? "http://localhost:8000");
  const headers = new Headers({ authorization: `Bearer ${token}` });
  const contentType = request.headers.get("content-type");
  if (contentType) headers.set("content-type", contentType);
  if (millId) headers.set("X-Mill-ID", millId);
  try {
    const upstream = await fetch(target, {
      method: request.method,
      headers,
      body: request.method === "GET" || request.method === "HEAD" ? undefined : await request.text(),
      cache: "no-store",
    });
    const body = await upstream.text();
    return new NextResponse(body, { status: upstream.status, headers: { "content-type": upstream.headers.get("content-type") ?? "application/json" } });
  } catch {
    return NextResponse.json({ error: "MillOS API is unavailable." }, { status: 503 });
  }
}

export const GET = proxy;
export const POST = proxy;
export const PATCH = proxy;
