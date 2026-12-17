"use client";
import { useState } from "react";

export function WorkspaceCreate() {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  return <main className="auth-main"><form className="auth-card auth-form" onSubmit={async e => {
    e.preventDefault(); setBusy(true); setError("");
    const name = new FormData(e.currentTarget).get("name");
    try {
      const response = await fetch("/api/millos/workspaces/me", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name }) });
      if (!response.ok) throw new Error("Workspace could not be saved. Please retry.");
      window.location.assign(new URL("/api/auth/restore", window.location.origin).href);
    } catch (e) { setError(e instanceof Error ? e.message : "Unable to connect"); setBusy(false); }
  }}><h1>Create your workspace</h1><p>Your account has no workspace yet.</p><label className="field-wrap">Mill name<input name="name" minLength={2} maxLength={160} required /></label>{error && <p role="alert">{error}</p>}<button className="button button-green" disabled={busy}>{busy ? "Saving…" : "Create workspace"}</button></form></main>;
}
