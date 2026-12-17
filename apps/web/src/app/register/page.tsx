import { cookies } from "next/headers";
import { RestoreSession } from "@/components/restore-session";
import { RegisterForm } from "@/components/auth-form";

export const instant = false;
export default async function RegisterPage() {
  if ((await cookies()).get("millos_access")?.value) return <RestoreSession />;
  return <RegisterForm />;
}
