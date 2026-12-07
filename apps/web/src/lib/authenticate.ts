import { NextRequest, NextResponse } from "next/server";
import { z } from "zod";

const loginSchema = z.object({ email: z.email(), password: z.string().min(1).max(128) });
const registerSchema = loginSchema.extend({
  display_name: z.string().trim().min(1).max(160),
  tenant_name: z.string().trim().min(2).max(160),
});

function getErrorMessage(detail: unknown, fallback: string): string {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    const messages = detail
      .map((issue) => {
        if (typeof issue === "string") return issue;
        if (issue && typeof issue === "object" && "msg" in issue && typeof issue.msg === "string") {
          return issue.msg;
        }
        return null;
      })
      .filter((message): message is string => message !== null);
    if (messages.length > 0) return messages.join(" ");
  }
  return fallback;
}

export async function authenticate(request: NextRequest, registering: boolean) {
  const input = await request.json().catch(() => null);
  const parsed = (registering ? registerSchema : loginSchema).safeParse(input);
  if (!parsed.success) {
    return NextResponse.json({ error: "Check the form fields and try again." }, { status: 422 });
  }
  const apiRoot = process.env.MILLOS_API_URL ?? "http://localhost:8000";
  try {
    const authResponse = await fetch(`${apiRoot}/api/v1/auth/${registering ? "register" : "login"}`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(parsed.data),
      cache: "no-store",
    });
    if (!authResponse.ok) {
      const result = await authResponse.json().catch(() => ({}));
      const fallback = registering ? "Account could not be created." : "Sign in could not be completed.";
      return NextResponse.json({ error: getErrorMessage(result.detail, fallback) }, { status: authResponse.status });
    }
    const { access_token: accessToken, expires_in: expiresIn } = await authResponse.json();
    const millsResponse = await fetch(`${apiRoot}/api/v1/tenants`, {
      headers: { authorization: `Bearer ${accessToken}` },
      cache: "no-store",
    });
    if (!millsResponse.ok) {
      return NextResponse.json({ error: "Account is ready, but its mill memberships could not be loaded." }, { status: 502 });
    }
    const mills = await millsResponse.json();
    const response = NextResponse.json({ mills, selectedMillId: mills.length === 1 ? mills[0].id : null });
    const secure = process.env.NODE_ENV === "production";
    response.cookies.set("millos_access", accessToken, { httpOnly: true, secure, sameSite: "lax", path: "/", maxAge: expiresIn });
    if (mills.length === 1) {
      response.cookies.set("millos_mill", mills[0].id, { httpOnly: true, secure, sameSite: "lax", path: "/", maxAge: expiresIn });
    }
    return response;
  } catch {
    return NextResponse.json({ error: "MillOS API is unavailable. Start the API and try again." }, { status: 503 });
  }
}
