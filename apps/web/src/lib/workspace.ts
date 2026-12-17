import { cookies } from "next/headers";

export type Workspace = { id: string; name: string; role: string };
export async function currentWorkspace() {
  const jar = await cookies();
  const token = jar.get("millos_access")?.value;
  const selected = jar.get("millos_mill")?.value;
  if (!token) return { state: "signed-out" as const, selected };
  try {
    const headers: Record<string, string> = { authorization: `Bearer ${token}` };
    if (selected && /^[0-9a-f-]{36}$/i.test(selected)) headers["X-Mill-ID"] = selected;
    const response = await fetch(`${process.env.MILLOS_API_URL ?? "http://localhost:8000"}/api/v1/workspaces/me`, { headers, cache: "no-store" });
    if (response.status === 401) return { state: "signed-out" as const, selected };
    if (!response.ok) return { state: "error" as const, selected };
    const { workspace } = await response.json() as { workspace: Workspace | null };
    return { state: workspace ? "ready" as const : "empty" as const, workspace, selected };
  } catch { return { state: "error" as const, selected }; }
}

export function secureCookie(url: URL) {
  return !["localhost", "127.0.0.1", "[::1]"].includes(url.hostname) || url.protocol === "https:";
}
