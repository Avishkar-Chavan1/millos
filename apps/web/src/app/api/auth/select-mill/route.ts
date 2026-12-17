import { secureCookie } from "@/lib/workspace";
import { cookies } from "next/headers";
import { NextRequest, NextResponse } from "next/server";
import { z } from "zod";

export async function POST(request: NextRequest) {
  const parsed = z.object({ mill_id: z.string().uuid() }).safeParse(await request.json().catch(() => null));
  const cookieJar = await cookies();
  const accessToken = cookieJar.get("millos_access")?.value;
  if (!accessToken) return NextResponse.json({ error: "Sign in required." }, { status: 401 });
  if (!parsed.success) return NextResponse.json({ error: "Select a valid mill." }, { status: 422 });
  try {
    const response = await fetch(`${process.env.MILLOS_API_URL ?? "http://localhost:8000"}/api/v1/tenants`, {
      headers: { authorization: `Bearer ${accessToken}` }, cache: "no-store",
    });
    if (!response.ok) return NextResponse.json({ error: "Memberships could not be checked." }, { status: 502 });
    const mills = await response.json();
    const selected = mills.find((mill: { id: string }) => mill.id === parsed.data.mill_id);
    if (!selected) return NextResponse.json({ error: "Mill not found." }, { status: 404 });
    const result = NextResponse.json({ selectedMillId: selected.id });
    result.cookies.set("millos_mill", selected.id, {
      httpOnly: true, secure: secureCookie(new URL(request.url)), sameSite: "lax", path: "/",
      maxAge: 30 * 86400,
    });
    return result;
  } catch {
    return NextResponse.json({ error: "MillOS API is unavailable." }, { status: 503 });
  }
}
