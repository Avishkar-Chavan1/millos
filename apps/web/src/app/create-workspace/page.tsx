import { RestoreSession } from "@/components/restore-session";
import { currentWorkspace } from "@/lib/workspace";
import { WorkspaceUnavailable } from "@/components/workspace-unavailable";
import { WorkspaceCreate } from "@/components/workspace-create";

export const instant = false;
export default async function CreateWorkspace() {
  const result = await currentWorkspace();
  if (result.state === "signed-out") return <RestoreSession />;
  if (result.state === "ready") return <RestoreSession />;
  if (result.state === "error") return <WorkspaceUnavailable />;
  return <WorkspaceCreate />;
}
