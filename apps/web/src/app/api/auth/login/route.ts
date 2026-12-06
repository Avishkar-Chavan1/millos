import { NextRequest } from "next/server";
import { authenticate } from "@/lib/authenticate";

export async function POST(request: NextRequest) {
  return authenticate(request, false);
}
