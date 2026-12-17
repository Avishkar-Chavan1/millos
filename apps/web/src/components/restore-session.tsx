"use client";
import { useEffect } from "react";

export function RestoreSession() {
  useEffect(() => {
    // A document navigation lets the route handler set cookies before rendering the dashboard.
    window.location.replace(new URL("/api/auth/restore", window.location.origin).href);
  }, []);
  return <main className="auth-main"><p role="status">Restoring your workspace…</p></main>;
}
