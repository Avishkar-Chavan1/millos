import { NextRequest, NextResponse } from "next/server";
import { currentWorkspace, secureCookie } from "@/lib/workspace";

export async function GET(request: NextRequest) {
  const result = await currentWorkspace();
  const destination = result.state === "signed-out" ? "/login" : result.state === "empty" ? "/create-workspace" : "/workspace";
  const response = NextResponse.redirect(new URL(destination, request.url));
  response.headers.set("Cache-Control", "no-store");
  if (result.state === "signed-out") {
    response.cookies.delete("millos_access");
    response.cookies.delete("millos_mill");
  }
  if (result.state === "ready" && result.workspace) response.cookies.set("millos_mill", result.workspace.id, {
    httpOnly: true, secure: secureCookie(new URL(request.url)), sameSite: "lax", path: "/", maxAge: 30 * 86400,
  });
  return response;
}
