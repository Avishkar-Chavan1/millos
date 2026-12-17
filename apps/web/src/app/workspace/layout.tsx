import { RestoreSession } from "@/components/restore-session";
import { redirect } from "next/navigation";
import { AppShell } from "@/components/app-shell";
import { QueryProvider } from "@/components/query-provider";
import { WorkspaceUnavailable } from "@/components/workspace-unavailable";
import { currentWorkspace } from "@/lib/workspace";

export const instant = false;
export default async function WorkspaceLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  const result = await currentWorkspace();
  if (result.state === "signed-out") return <RestoreSession />;
  if (result.state === "error") return <WorkspaceUnavailable />;
  if (!result.workspace) redirect("/create-workspace");
  if (result.selected !== result.workspace.id) return <RestoreSession />;
  return <QueryProvider key={result.workspace.id}><AppShell millName={result.workspace.name} role={result.workspace.role}>{children}</AppShell></QueryProvider>;
}
