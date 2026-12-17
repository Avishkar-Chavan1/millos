import { cookies } from "next/headers";
import { RestoreSession } from "@/components/restore-session";
import Link from "next/link";
import { Activity, ArrowRight, ClipboardList, Gauge, Layers3, ShieldCheck, Wrench } from "lucide-react";

const capabilities = [
  { icon: Activity, title: "Production reporting", body: "Shift-attributed records with source, unit and approval history." },
  { icon: Wrench, title: "Breakdown follow-through", body: "Report issues, assign ownership and keep resolution visible." },
  { icon: ClipboardList, title: "Shift handovers", body: "Carry open actions forward and track acknowledgement." },
  { icon: Gauge, title: "Machine data, when ready", body: "Start manually and add authorized, read-only integrations over time." },
];

export const instant = false;
export default async function Home() {
  if ((await cookies()).get("millos_access")?.value) return <RestoreSession />;
  return (
    <main className="marketing-page">
      <header className="marketing-nav">
        <Link className="brand-lockup" href="/" aria-label="MillOS home"><span className="brand-mark">M</span><span>MillOS</span></Link>
        <nav aria-label="Main navigation"><a href="#platform">Platform</a><a href="#approach">Approach</a><a href="#security">Security</a></nav>
        <div className="nav-actions"><Link className="nav-login" href="/login">Sign in</Link><Link className="button button-dark button-small" href="/login">Explore workspace <ArrowRight size={15} /></Link></div>
      </header>
      <section className="hero-section">
        <div className="hero-copy">
          <div className="eyebrow"><span className="eyebrow-dot" /> MILL OPERATIONS, CONNECTED</div>
          <h1>One clear view of the work that keeps a mill running.</h1>
          <p className="hero-lede">MillOS brings production reporting, breakdown follow-through and shift handovers into a practical operations workspace—starting with the workflows your team already owns.</p>
          <div className="hero-actions"><Link className="button button-green" href="/login">Explore the workspace <ArrowRight size={16} /></Link><a className="text-link" href="#platform">See what it covers <span>↓</span></a></div>
          <div className="hero-footnote"><ShieldCheck size={16} /> Manual first. Integrations only with mill authorization.</div>
        </div>
        <div className="hero-art" aria-label="Illustration of an operations workspace">
          <div className="art-label"><span className="art-label-icon"><Layers3 size={15} /></span> OPERATIONS WORKSPACE <span className="art-status">● READY TO CONFIGURE</span></div>
          <div className="art-grid">
            <div className="art-panel art-panel-wide"><div className="art-panel-top"><span>Production records</span><span className="art-muted">No entries yet</span></div><div className="art-empty-chart"><div className="chart-rule" /><div className="chart-rule" /><div className="chart-rule" /><div className="chart-empty-icon"><Activity size={20} /></div><span>Connect your team&apos;s first shift report</span></div></div>
            <div className="art-panel"><div className="art-panel-top"><span>Open work</span><span className="art-count">—</span></div><div className="art-task"><span className="task-dot task-amber" /><span>Breakdowns</span><b>Awaiting records</b></div><div className="art-task"><span className="task-dot task-blue" /><span>Handovers</span><b>Awaiting records</b></div></div>
            <div className="art-panel art-panel-note"><div className="art-panel-top"><span>Data source</span><span className="source-pill">MANUAL</span></div><p>Every reading keeps its unit, event time and source attached.</p></div>
          </div>
          <div className="art-footer"><span><span className="footer-dot" /> No live machine connection</span><span>Mill configuration required</span></div>
        </div>
      </section>
      <section className="trust-strip" id="approach"><span>BUILT AROUND REAL OPERATIONS</span><div><b>01</b> Clear ownership</div><div><b>02</b> Traceable entries</div><div><b>03</b> Authorized connectivity</div></section>
      <section className="capabilities-section" id="platform">
        <div className="section-heading"><div><div className="eyebrow">THE OPERATIONS LAYER</div><h2>Useful on day one.<br />Ready to connect over time.</h2></div><p>Start with people-entered records and clear handoffs. Add data from existing systems only when the mill approves the source and interface.</p></div>
        <div className="capability-grid">{capabilities.map(({ icon: Icon, title, body }, index) => <article className="capability" key={title}><div className="capability-head"><span className="capability-icon"><Icon size={19} /></span><span className="capability-index">0{index + 1}</span></div><h3>{title}</h3><p>{body}</p></article>)}</div>
      </section>
      <section className="security-band" id="security"><div className="security-icon"><ShieldCheck size={21} /></div><div><h2>Operational visibility, with clear boundaries.</h2><p>MillOS does not control plant equipment. Tenant isolation, permissions and data-source traceability are core engineering requirements.</p></div><Link className="text-link" href="/login">Open workspace <ArrowRight size={15} /></Link></section>
      <footer className="site-footer"><Link className="brand-lockup" href="/"><span className="brand-mark">M</span><span>MillOS</span></Link><span>Operations software for process industries</span><span>Early access · Maharashtra, India</span></footer>
    </main>
  );
}
