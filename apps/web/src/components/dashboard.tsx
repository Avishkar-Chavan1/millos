import Link from "next/link";
import type { ReactNode } from "react";
import { Activity, ArrowRight, Boxes, ClipboardCheck, Plus, RefreshCw, Wrench } from "lucide-react";
import { ShiftChart } from "@/components/shift-chart";

type Overview = {
  as_of: string;
  data_status: "available" | "empty";
  equipment_count: number;
  open_breakdowns: number;
  latest_production_received_at: string | null;
  latest_shift_report_submitted_at: string | null;
  note: string;
};

function formatTime(value: string | null) {
  if (!value) return "No records yet";
  return new Intl.DateTimeFormat("en-IN", { dateStyle: "medium", timeStyle: "short", timeZone: "Asia/Kolkata" }).format(new Date(value));
}

export function Dashboard({ overview, error }: { overview: Overview | null; error: string }) {
  return <main className="dashboard-page">
    <div className="page-title-row"><div><div className="eyebrow">OPERATIONS</div><h1 className="page-title">Overview</h1><p className="page-subtitle">A current view of recorded operational work.</p></div><div className="page-actions"><span className="evaluation-badge"><span /> Evaluation workspace</span></div></div>
    {error && <div className="inline-alert alert-error" role="alert"><span>{error}</span><a href="/workspace">Retry <RefreshCw size={13} /></a></div>}
    {overview && <div className="freshness-strip"><span className="freshness-dot" /> Data checked {formatTime(overview.as_of)} <span className="freshness-divider" /> Manual entries only <span className="freshness-divider" /> No live machine connection</div>}
    <section className="summary-grid" aria-label="Operational summary">
      <article className="summary-panel"><div className="summary-panel-label"><span className="summary-icon"><Boxes size={16} /></span> Registered equipment</div><div className="summary-number">{overview ? overview.equipment_count : "—"}</div><div className="summary-caption">Equipment records in this mill</div></article>
      <article className="summary-panel"><div className="summary-panel-label"><span className="summary-icon amber"><Wrench size={16} /></span> Open breakdowns</div><div className="summary-number">{overview ? overview.open_breakdowns : "—"}</div><div className="summary-caption">Reported and not yet resolved</div></article>
      <article className="summary-panel freshness-panel"><div className="summary-panel-label"><span className="summary-icon blue"><Activity size={16} /></span> Latest production entry</div><div className="freshness-value">{formatTime(overview?.latest_production_received_at ?? null)}</div><div className="summary-caption">Receipt time · source shown per record</div></article>
      <article className="summary-panel freshness-panel"><div className="summary-panel-label"><span className="summary-icon"><ClipboardCheck size={16} /></span> Latest handover</div><div className="freshness-value">{formatTime(overview?.latest_shift_report_submitted_at ?? null)}</div><div className="summary-caption">Submission time · awaiting workflow data</div></article>
    </section>
    {overview && <ShiftChart />}
    {overview?.data_status === "empty" && <section className="empty-workspace"><div className="empty-mark"><Activity size={21} /></div><div className="empty-copy"><h2>Your workspace is ready for its first records</h2><p>There is no operational data in this mill yet. Add a department and equipment, then enter a production record or handover. This workspace contains no simulated factory readings.</p></div><Link className="button button-dark" href="/workspace/equipment"><Plus size={16} /> Set up equipment <ArrowRight size={15} /></Link></section>}
    {overview?.data_status === "available" && <div className="dashboard-columns"><section className="content-panel"><div className="panel-heading"><div><h2>Operational records</h2><p>Current data from this mill</p></div><span className="record-source">SOURCE ATTRIBUTED</span></div><div className="records-list"><RecordLink icon={<Activity size={16} />} title="Production" body="Review manual entries and their units" href="/workspace/production" /><RecordLink icon={<Wrench size={16} />} title="Breakdowns" body="See open work and resolution history" href="/workspace/breakdowns" /><RecordLink icon={<ClipboardCheck size={16} />} title="Shift handovers" body="Review submitted notes and acknowledgement" href="/workspace/handovers" /></div></section><section className="content-panel freshness-details"><div className="panel-heading"><div><h2>Data quality</h2><p>Freshness and source status</p></div></div><p>{overview.note}</p><div className="quality-line"><span>Machine telemetry</span><b>Not connected</b></div><div className="quality-line"><span>Production source</span><b>Manual</b></div></section></div>}
  </main>;
}

function RecordLink({ icon, title, body, href }: { icon: ReactNode; title: string; body: string; href: string }) {
  return <Link className="record-link" href={href}><span className="record-link-icon">{icon}</span><span><b>{title}</b><small>{body}</small></span><ArrowRight size={15} /></Link>;
}
