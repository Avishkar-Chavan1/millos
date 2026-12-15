import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { AppShell } from "@/components/app-shell";
import { QueryProvider } from "@/components/query-provider";

export const instant = false;

export default async function WorkspaceLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  const jar = await cookies();
  const token = jar.get("millos_access")?.value;
  const millId = jar.get("millos_mill")?.value;
  if (!token) redirect("/login");
  if (!millId) redirect("/select-mill");
  let millName = "Mill workspace";
  let role: string | undefined;
  try {
    const response = await fetch(`${process.env.MILLOS_API_URL ?? "http://localhost:8000"}/api/v1/tenants`, {
      headers: { authorization: `Bearer ${token}` }, cache: "no-store",
    });
    if (response.status === 401) redirect("/login");
    if (response.ok) {
      const mills = await response.json();
      const selectedMill = mills.find((mill: { id: string }) => mill.id === millId);
      millName = selectedMill?.name ?? millName;
      role = selectedMill?.role;
    }
  } catch (error) {
    if (error && typeof error === "object" && "digest" in error) throw error;
  }
  return <QueryProvider key={millId}><AppShell millName={millName} role={role}>{children}</AppShell></QueryProvider>;
}
