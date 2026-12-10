"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { forwardRef, useState, type InputHTMLAttributes, type ReactNode } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { ArrowLeft, ArrowRight, LockKeyhole } from "lucide-react";

const loginSchema = z.object({ email: z.email("Enter a valid email address."), password: z.string().min(1, "Enter your password.") });
const registerSchema = loginSchema.extend({
  displayName: z.string().trim().min(1, "Enter your name."),
  tenantName: z.string().trim().min(2, "Enter your mill name."),
  password: z.string().min(12, "Use at least 12 characters."),
});
type LoginValues = z.infer<typeof loginSchema>;
type RegisterValues = z.infer<typeof registerSchema>;

export function LoginForm() {
  const router = useRouter();
  const [serverError, setServerError] = useState("");
  const form = useForm<LoginValues>({ resolver: zodResolver(loginSchema), defaultValues: { email: "", password: "" } });
  async function submit(values: LoginValues) {
    setServerError("");
    const response = await fetch("/api/auth/login", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(values) });
    const body = await response.json().catch(() => ({}));
    if (!response.ok) { setServerError(body.error ?? "Sign in could not be completed."); return; }
    router.push(body.mills?.length > 1 ? "/select-mill" : "/workspace");
    router.refresh();
  }
  return <AuthFrame title="Welcome back" subtitle="Sign in to your mill workspace.">
    <form className="auth-form" method="post" onSubmit={form.handleSubmit(submit)} noValidate>
      <Field label="Work email" type="email" autoComplete="email" error={form.formState.errors.email?.message} {...form.register("email")} />
      <Field label="Password" type="password" autoComplete="current-password" error={form.formState.errors.password?.message} {...form.register("password")} />
      {serverError && <div className="form-error" role="alert">{serverError}</div>}
      <button className="button button-green auth-submit" disabled={form.formState.isSubmitting}>{form.formState.isSubmitting ? "Signing in…" : "Sign in"}<ArrowRight size={16} /></button>
    </form>
    <p className="auth-switch">Evaluating MillOS? <Link href="/register">Create an evaluation account</Link></p>
  </AuthFrame>;
}

export function RegisterForm() {
  const router = useRouter();
  const [serverError, setServerError] = useState("");
  const form = useForm<RegisterValues>({ resolver: zodResolver(registerSchema), defaultValues: { email: "", password: "", displayName: "", tenantName: "" } });
  async function submit(values: RegisterValues) {
    setServerError("");
    const response = await fetch("/api/auth/register", {
      method: "POST", headers: { "content-type": "application/json" },
      body: JSON.stringify({ email: values.email, password: values.password, display_name: values.displayName, tenant_name: values.tenantName }),
    });
    const body = await response.json().catch(() => ({}));
    if (!response.ok) { setServerError(body.error ?? "Account could not be created."); return; }
    router.push("/workspace");
    router.refresh();
  }
  return <AuthFrame title="Create an evaluation workspace" subtitle="Use synthetic or non-sensitive information while MillOS is in early access.">
    <form className="auth-form" method="post" onSubmit={form.handleSubmit(submit)} noValidate>
      <Field label="Your name" autoComplete="name" error={form.formState.errors.displayName?.message} {...form.register("displayName")} />
      <Field label="Mill or organization" autoComplete="organization" error={form.formState.errors.tenantName?.message} {...form.register("tenantName")} />
      <Field label="Work email" type="email" autoComplete="email" error={form.formState.errors.email?.message} {...form.register("email")} />
      <Field label="Password" type="password" autoComplete="new-password" error={form.formState.errors.password?.message} {...form.register("password")} />
      {serverError && <div className="form-error" role="alert">{serverError}</div>}
      <button className="button button-green auth-submit" disabled={form.formState.isSubmitting}>{form.formState.isSubmitting ? "Creating workspace…" : "Create workspace"}<ArrowRight size={16} /></button>
    </form>
    <p className="auth-legal">Local evaluation only. Email verification and recovery are not yet configured; do not use this for real mill records.</p>
    <p className="auth-switch">Already have an account? <Link href="/login">Sign in</Link></p>
  </AuthFrame>;
}

function AuthFrame({ title, subtitle, children }: { title: string; subtitle: string; children: ReactNode }) {
  return <main className="auth-page"><div className="auth-aside"><Link className="brand-lockup" href="/"><span className="brand-mark">M</span><span>MillOS</span></Link><div className="auth-aside-copy"><span className="eyebrow">MILL OPERATIONS WORKSPACE</span><h1>Make every handover count.</h1><p>Production records, maintenance follow-through and shift context in one place.</p></div><span className="auth-aside-foot">Early access · Maharashtra, India</span></div><section className="auth-main"><div className="auth-card"><Link className="back-link" href="/"><ArrowLeft size={15} /> MillOS home</Link><div className="auth-heading"><span className="auth-lock"><LockKeyhole size={18} /></span><h2>{title}</h2><p>{subtitle}</p></div>{children}</div><p className="auth-caption">A configurable operations layer. No machine-control commands.</p></section></main>;
}

type FieldProps = InputHTMLAttributes<HTMLInputElement> & { label: string; error?: string };
const Field = forwardRef<HTMLInputElement, FieldProps>(function Field({ label, error, id, ...props }, ref) {
  const fieldId = id ?? props.name;
  return <div className="field-wrap"><label htmlFor={fieldId}>{label}</label><input id={fieldId} ref={ref} aria-invalid={Boolean(error)} aria-describedby={error ? `${fieldId}-error` : undefined} {...props} />{error && <span className="field-error" id={`${fieldId}-error`}>{error}</span>}</div>;
});
