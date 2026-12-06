"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { ArrowRight, Factory } from "lucide-react";

type Mill = { id: string; name: string; timezone: string; role: string };

export function MillSelector({ mills }: { mills: Mill[] }) {
  const router = useRouter();
  const [selected, setSelected] = useState(mills[0]?.id ?? "");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true); setError("");
    const response = await fetch("/api/auth/select-mill", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ mill_id: selected }) });
    const body = await response.json().catch(() => ({}));
    setSaving(false);
    if (!response.ok) { setError(body.error ?? "Mill selection could not be saved."); return; }
    router.push("/workspace"); router.refresh();
  }
  return <main className="auth-page"><div className="auth-aside"><Link className="brand-lockup" href="/"><span className="brand-mark">M</span><span>MillOS</span></Link><div className="auth-aside-copy"><span className="eyebrow">MILL WORKSPACE</span><h1>Your work, in the right place.</h1><p>Choose a mill you are authorized to access.</p></div><span className="auth-aside-foot">Access is checked by the MillOS API.</span></div><section className="auth-main"><div className="auth-card"><div className="auth-heading"><span className="auth-lock"><Factory size={18} /></span><h2>Select a mill</h2><p>Your account has access to more than one mill.</p></div><form className="mill-select-list" onSubmit={submit}>{mills.map((mill) => <label className={`mill-option ${selected === mill.id ? "selected" : ""}`} key={mill.id}><input type="radio" name="mill" value={mill.id} checked={selected === mill.id} onChange={() => setSelected(mill.id)} /><span className="mill-option-copy"><b>{mill.name}</b><small>{mill.role.replaceAll("_", " ")} · {mill.timezone}</small></span></label>)}{error && <div className="form-error" role="alert">{error}</div>}<button className="button button-green auth-submit" disabled={saving || !selected}>{saving ? "Opening workspace…" : "Continue"}<ArrowRight size={16} /></button></form></div></section></main>;
}
