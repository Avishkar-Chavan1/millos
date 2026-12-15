import { cookies } from "next/headers";
import { Dashboard } from "@/components/dashboard";

export const instant = false;

export default async function WorkspacePage() {
  const jar = await cookies();
  const token = jar.get("millos_access")?.value ?? "";
  const millId = jar.get("millos_mill")?.value ?? "";
  let overview = null;
  let error = "";
  try {
    const response = await fetch(`${process.env.MILLOS_API_URL ?? "http://localhost:8000"}/api/v1/dashboard/overview`, {
      headers: { authorization: `Bearer ${token}`, "X-Mill-ID": millId }, cache: "no-store",
    });
    if (response.ok) overview = await response.json();
    else error = "The operations overview could not be loaded. Check API readiness and try again.";
  } catch {
    error = "MillOS API is unavailable. No operational data is being shown.";
  }
  return <Dashboard overview={overview} error={error} />;
}
