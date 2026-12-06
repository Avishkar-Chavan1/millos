import { NextResponse } from "next/server";

export async function POST() {
  const response = NextResponse.json({ ok: true });
  response.cookies.delete("millos_access");
  response.cookies.delete("millos_mill");
  return response;
}
