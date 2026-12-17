import { cookies } from "next/headers";
import { RestoreSession } from "@/components/restore-session";
import { LoginForm } from "@/components/auth-form";

export const instant = false;
export default async function LoginPage() {
  if ((await cookies()).get("millos_access")?.value) return <RestoreSession />;
  return <LoginForm />;
}
