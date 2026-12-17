import { RestoreSession } from "@/components/restore-session";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { MillSelector } from "@/components/mill-selector";

export const instant = false;

export default async function SelectMillPage() {
  const jar = await cookies();
  const token = jar.get("millos_access")?.value;
  if (!token) redirect("/login");
  const response = await fetch(`${process.env.MILLOS_API_URL ?? "http://localhost:8000"}/api/v1/tenants`, {
    headers: { authorization: `Bearer ${token}` }, cache: "no-store",
  }).catch(() => null);
  if (!response?.ok) return <main className="auth-page"><div className="auth-card"><h1>MillOS is unavailable</h1><p>We could not verify this account&apos;s mill memberships. Check API readiness and try again.</p><a className="button button-dark" href="/login">Return to sign in</a></div></main>;
  const mills = await response.json();
  if (mills.length === 0) return <RestoreSession />;
  if (mills.length === 1) return <RestoreSession />;
  return <MillSelector mills={mills} />;
}
