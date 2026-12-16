"use client";

import Link from "next/link";
import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Activity, ArrowUpRight, Factory, Flame, Droplets, Zap, RefreshCw } from "lucide-react";
import { useMillRole } from "./app-shell";
import styles from "./process-workspace.module.css";

type Metric = { key: string; label: string; stage: string; unit: string; low: number; high: number };
type Sample = { at: string | null; values: Record<string, number | null> };
type ProcessData = {
  statuses: Record<string, { at: string; quality: string; source: string; stale: boolean }>; truncated: boolean;
  mode: string; metrics: Metric[]; history: Sample[]; latest: Sample; stale: boolean; rejected: number;
  alerts: (Metric & { value: number })[]; balances: Record<string, number | null>;
};
const stages = ["milling", "clarification", "evaporation", "crystallization", "boilers", "power", "water"];
const titles: Record<string, string> = { overview: "Plant Overview", simulation: "Simulation workspace", milling: "Milling & extraction", clarification: "Juice clarification", evaporation: "Evaporation", crystallization: "Crystallization & sugar", boilers: "Boilers & steam", power: "Power & cogeneration", water: "Water & condensate", reports: "Process reports", configuration: "Process configuration" };
const stageMetrics = ["cane_rate", "juice_ph", "syrup_brix", "sugar_rate"];
const format = (value: number | null | undefined) => value == null ? "—" : Number(value).toLocaleString("en-IN", { maximumFractionDigits: 2 });
const dateLabel = (at: string | null) => at ? new Date(at).toLocaleString("en-IN", { timeZone: "UTC", month: "short", day: "numeric", hour: "2-digit", minute: "2-digit", hour12: false }) : "No readings";

function Trend({ history, metric }: { history: Sample[]; metric: Metric }) {
  const values = history.map(s => s.values[metric.key]).filter(v => v != null);
  if (!values.length) return <p className={styles.empty}>No history for this metric. Record a reading using its configured metric key and unit.</p>;
  const min = Math.min(...values, Number(metric.low));
  const max = Math.max(...values, Number(metric.high));
  const y = (v: number) => 150 - (v - min) / (max - min || 1) * 120;
  const start = Date.parse(history[0].at!);
  const end = Date.parse(history.at(-1)!.at!);
  const x = (i: number) => 35 + (Date.parse(history[i].at!) - start) / (end - start || 1) * 825;
  const path = history.map((s, i) => s.values[metric.key] == null ? "" : `${i === 0 || history[i - 1].values[metric.key] == null ? "M" : "L"}${x(i)},${y(s.values[metric.key]!)}`).join(" ");
  return <><svg className={styles.chart} viewBox="0 0 900 190" role="img" aria-label={`${metric.label} history in ${metric.unit}; ${values.length} readings`}>
    <rect x="35" y={y(Number(metric.high))} width="825" height={Math.max(1, y(Number(metric.low)) - y(Number(metric.high)))} fill="#eaf5ed" />
    {[min, (min + max) / 2, max].map((v, i) => <g key={i}><line x1="35" x2="860" y1={y(v)} y2={y(v)} stroke="#dce5e3" strokeDasharray="3 5" /><text x="0" y={y(v) - 5} fontSize="10" fill="#71827d">{format(v)}</text></g>)}
    <path d={path} fill="none" stroke="#147d62" strokeWidth="2.5" />
    {values.length === 1 && <circle cx={x(history.findIndex(s => s.values[metric.key] != null))} cy={y(values[0])} r="4" fill="#147d62" />}
    <text x="35" y="183" fontSize="10" fill="#71827d">{dateLabel(history[0].at)} UTC</text><text x="860" y="183" textAnchor="end" fontSize="10" fill="#71827d">{dateLabel(history.at(-1)?.at ?? null)} UTC</text>
  </svg><p className={styles.muted}>Shaded band: target {format(metric.low)}–{format(metric.high)} {metric.unit}. {values.length} samples. Latest {format(values.at(-1))} {metric.unit}.</p></>;
}

function TargetForm({ metric, mode }: { metric: Metric; mode: string }) {
  const cache = useQueryClient();
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  return <form className={styles.target} onSubmit={async event => {
    event.preventDefault(); setBusy(true); setMessage("");
    const fields = new FormData(event.currentTarget);
    try {
      const response = await fetch("/api/millos/process/targets", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ mode, metric_key: metric.key, low: Number(fields.get("low")), high: Number(fields.get("high")) }) });
      if (!response.ok) throw new Error(response.status === 403 ? "Only mill owners and factory managers can change targets." : "Could not save. Check that lower target is less than upper target.");
      await cache.invalidateQueries({ queryKey: ["process"] }); setMessage("Target saved.");
    } catch (error) { setMessage(error instanceof Error ? error.message : "Unable to save target."); } finally { setBusy(false); }
  }}><div><b>{metric.label}</b><small>{metric.unit} · {metric.key}</small></div><label>Lower target<input aria-label={`${metric.label} lower target`} name="low" type="number" step="any" min="0" max="100000" required defaultValue={metric.low} /></label><label>Upper target<input aria-label={`${metric.label} upper target`} name="high" type="number" step="any" min="0" max="100000" required defaultValue={metric.high} /></label><button disabled={busy}>{busy ? "Saving…" : "Save target"}</button><span role="status">{message}</span></form>;
}

export function ProcessWorkspace({ section, simulation = false }: { section: string; simulation?: boolean }) {
  const mode = simulation ? "simulation" : "recorded";
  const [days, setDays] = useState(30);
  const [selected, setSelected] = useState("");
  const [stream, setStream] = useState<string | null>(null);
  const role = useMillRole();
  const query = useQuery<ProcessData>({ queryKey: ["process", mode, days], queryFn: async ({ signal }) => {
    const response = await fetch(`/api/millos/process/view?mode=${mode}&days=${days}`, { signal });
    if (!response.ok) throw new Error("Process data is unavailable. Check the API and database migration, then retry.");
    return response.json();
  }, refetchInterval: simulation ? 60000 : 5000 });
  const data = query.data;
  const href = (stage: string) => `/workspace/process/${stage}${simulation ? "?mode=simulation" : ""}`;
  const department = stages.includes(section);
  const metrics = data?.metrics.filter(m => !department || m.stage === section) ?? [];
  const metric = metrics.find(m => m.key === selected) ?? metrics[0];
  const values = data?.latest.values ?? {};
  const overviewKeys = ["cane_rate", "sugar_rate", "extraction", "steam_rate", "power_generated", "loss_rate"];
  const cards = department ? metrics : data?.metrics.filter(m => overviewKeys.includes(m.key)) ?? [];
  function download() {
    if (!data) return;
    const csv = ["mode,timestamp_utc,metric,unit,value", ...data.history.flatMap(s => data.metrics.filter(m => s.values[m.key] != null).map(m => `${mode},${s.at},${m.key},${m.unit},${s.values[m.key]}`))].join("\r\n");
    const url = URL.createObjectURL(new Blob(["\uFEFF" + csv], { type: "text/csv;charset=utf-8" }));
    const a = document.createElement("a"); a.href = url; a.download = `millos-${mode}-${days}-days.csv`; a.click(); URL.revokeObjectURL(url);
  }
  return <div className={styles.workspace}>
    <div className={styles.heading}><div><div className={styles.eyebrow}>PROCESS INTELLIGENCE / {simulation ? "DEMONSTRATION" : "MILL WORKSPACE"}</div><h1>{titles[section]}</h1><p>From cane intake to finished sugar. Every stage, in view.</p></div><div className={styles.actions}><Link href={simulation ? "/workspace" : "/workspace/process/simulation"}>{simulation ? "Return to recorded data" : "Open simulation"}<ArrowUpRight size={14} /></Link><button aria-label="Refresh process data" onClick={() => query.refetch()}><RefreshCw size={15} /></button></div></div>
    <div className={simulation ? styles.demo : styles.source}><b>{simulation ? "SIMULATION · SYNTHETIC DATA" : "RECORDED PROCESS DATA"}</b><span>{simulation ? "30 days of generated hourly readings. Demonstration only; no mill records are created." : "Manual, imported and gateway measurements. Missing readings are never filled with demo data."}</span></div>
    <nav className={styles.tabs} aria-label="Process departments"><Link href={simulation ? href("simulation") : "/workspace"}>Plant overview</Link>{stages.map(s => <Link aria-current={s === section ? "page" : undefined} key={s} href={href(s)}>{s}</Link>)}</nav>
    {query.isPending && <p role="status">Loading process readings…</p>}
    {query.isError && <p role="alert" className={styles.warning}>{query.error.message} <button onClick={() => query.refetch()}>Retry</button></p>}
    {data && <>
      <div className={styles.freshness}><span><Activity size={13} /> {data.latest.at ? `Latest sample: ${dateLabel(data.latest.at)} UTC` : "No process readings available"}</span><span>{data.stale ? "STALE · inspect metric timestamps" : data.latest.at ? "Latest sample" : "Awaiting data"} · Refreshes automatically</span></div>
      {data.stale && <p className={styles.warning}>Some readings are stale: gateway measurements after 60 seconds; imports/manual readings after 2 hours. Stale readings do not generate current threshold alerts.</p>}
      {data.truncated && <p className={styles.warning}>History is limited to the latest 10,000 measurements per source. Choose a shorter period for more detail.</p>}
      {data.rejected > 0 && <p className={styles.warning}>{data.rejected} readings excluded because units or values did not match the metric definition.</p>}
      {!data.history.length && <div className={styles.empty}><h2>Your process workspace is ready</h2><p>Import a CSV/Excel file or connect a gateway in Data connections, or explore the synthetic plant in Simulation.</p><Link href="/workspace/connections">Import or connect data →</Link></div>}
      {section === "configuration" ? <section className={styles.panel}><h2>Targets & metric definitions</h2><p>Targets apply only to this mill and <b>{mode}</b> mode. Values outside the inclusive range generate process alerts.</p>{!["mill_owner", "factory_manager"].includes(role ?? "") && <p>Only mill owners and factory managers can edit targets.</p>}{data.metrics.map(m => ["mill_owner", "factory_manager"].includes(role ?? "") ? <TargetForm key={`${mode}-${m.key}`} metric={m} mode={mode} /> : <p key={m.key}>{m.label}: {format(m.low)}–{format(m.high)} {m.unit} · {m.key}</p>)}<p>Record simultaneous samples through Operations → Production using these exact keys and units. Balances require all inputs at the same timestamp. No machine control is provided.</p></section> : <>
      <div className={styles.cards}>{cards.map(m => { const v = values[m.key]; const status = data.statuses?.[m.key]; const alert = v != null && !status?.stale && (v < m.low || v > m.high); return <Link href={href(m.stage)} className={styles.card} key={m.key}><span>{m.label}<ArrowUpRight size={14} /></span><strong>{format(v)} <small>{m.unit}</small></strong><div className={alert ? styles.bad : styles.good}>{status?.stale ? "Stale reading" : status?.quality && status.quality !== "good" ? `${status.quality} quality` : v == null ? "No reading" : alert ? "Outside target" : "Within target"}<small>{status ? `${status.source} · ${dateLabel(status.at)} UTC` : ""}</small><small>Target {format(m.low)}–{format(m.high)}</small></div></Link>; })}</div>
      {!department && section !== "reports" && <section className={styles.panel}><div className={styles.panelTitle}><div><h2>Cane → sugar</h2><p>Select equipment to inspect its process. Select a stream to see its flow.</p></div><span className={styles.tag}>PROCESS FLOW</span></div><div className={styles.flow}>{stages.slice(0, 4).map((s, i) => <div className={styles.flowStep} key={s}><Link className={styles.equipment} href={href(s)}><Factory size={27} /><b>{titles[s]}</b><span>{format(values[stageMetrics[i]])} {data.metrics.find(m => m.key === stageMetrics[i])?.unit}</span><small>{data.statuses?.[stageMetrics[i]]?.stale ? "Stale reading" : data.alerts.some(a => a.stage === s) ? "⚠ Outside target" : values[stageMetrics[i]] == null ? "No data" : "Within target"}</small></Link>{i < 3 && <button className={styles.stream} onClick={() => setStream(["juice_rate", "clear_juice_rate", "syrup_rate"][i])}>{["Mixed juice", "Clarified juice", "Syrup"][i]}<span>⟶</span></button>}</div>)}</div><div className={styles.utilities}><button onClick={() => setStream("bagasse_rate")}>↳ Bagasse to boilers</button><Link href={href("boilers")}><Flame size={18} /> Boilers & steam</Link><Link href={href("power")}><Zap size={18} /> Cogeneration</Link><Link href={href("water")}><Droplets size={18} /> Water circuit</Link><button onClick={() => setStream("sugar_rate")}>Finished sugar →</button><button onClick={() => setStream("molasses_rate")}>Molasses →</button></div>{stream && <div className={styles.streamDetail} role="status"><b>{data.metrics.find(m => m.key === stream)?.label}</b><span>{format(values[stream])} {data.metrics.find(m => m.key === stream)?.unit} · {mode} sample</span><button onClick={() => setStream(null)}>Close stream</button></div>}</section>}
      <div className={styles.columns}><section className={styles.panel}><div className={styles.panelTitle}><div><h2>Historical performance</h2><p>Process readings · UTC</p></div><label>Period<select aria-label="History period" value={days} onChange={e => setDays(Number(e.target.value))}><option value={1}>24 hours</option><option value={7}>7 days</option><option value={30}>30 days</option></select></label></div><label className={styles.metricSelect}>Metric<select value={metric?.key ?? ""} onChange={e => setSelected(e.target.value)}>{metrics.map(m => <option key={m.key} value={m.key}>{m.label} ({m.unit})</option>)}</select></label>{metric && <Trend history={data.history} metric={metric} />}<details><summary>View accessible data table</summary><div className={styles.tableWrap}><table><thead><tr><th>Timestamp (UTC)</th><th>{metric?.label} ({metric?.unit})</th></tr></thead><tbody>{data.history.map(s => <tr key={s.at}><td>{dateLabel(s.at)}</td><td>{format(s.values[metric?.key ?? ""])}</td></tr>)}</tbody></table></div></details></section>
      <section className={styles.panel}><div className={styles.panelTitle}><div><h2>Process alerts</h2><p>Latest sample · {mode}</p></div><span className={styles.tag}>{data.alerts.filter(a => !department || a.stage === section).length} OPEN</span></div>{data.alerts.filter(a => !department || a.stage === section).map(a => <Link className={styles.alert} href={href(a.stage)} key={a.key}><b>{a.label}</b><span>{format(a.value)} {a.unit} · Target {format(a.low)}–{format(a.high)}</span><small>Inspect {a.stage} →</small></Link>)}{!data.alerts.some(a => !department || a.stage === section) && <p className={styles.empty}>{data.latest.at ? "No threshold excursions in available readings." : "Awaiting readings. Alert status is unknown."}</p>}<Link className={styles.textLink} href={href("configuration")}>Configure targets →</Link></section></div>
      <section className={styles.panel}><div className={styles.panelTitle}><div><h2>Mass & energy balance</h2><p>Same-sample process estimates. Missing inputs produce no result.</p></div><Link href={href("reports")}>View reports →</Link></div><div className={styles.balance}>{[["recovery_percent", "Sugar recovery", "%"], ["steam_percent_cane", "Steam on cane", "%"], ["power_export_mw", "Net power export", "MW"], ["mass_residual_tph", "Mass residual", "t/h"], ["steam_duty_mw", "Estimated steam duty", "MW"], ["fuel_input_mw", "Boiler fuel input", "MW"], ["boiler_useful_mw", "Useful boiler heat", "MW"], ["boiler_loss_mw", "Boiler energy loss", "MW"]].map(([key, label, unit]) => <div key={key}><span>{label}</span><strong>{format(data.balances[key])} <small>{unit}</small></strong></div>)}</div><details><summary>Calculation basis & limitations</summary><p>Recovery = sugar ÷ cane × 100. Steam on cane = process steam ÷ cane × 100. Export = generated − internal power. Mass residual = cane + imbibition − bagasse − sugar − filter cake − molasses − evaporated water − unaccounted mass. Steam duty assumes a fixed enthalpy drop of 2,200 kJ/kg: steam t/h × 2,200 ÷ 3,600. Boiler fuel input = bagasse burned × heating value ÷ 3,600. Useful boiler heat = boiler steam × (steam enthalpy − feedwater enthalpy) ÷ 3,600. Boiler energy loss = fuel input − useful heat; a negative value indicates inconsistent inputs. No division result is returned for zero cane. Simulation streams close by construction; this does not validate real plant performance.</p></details></section>
      {section === "reports" && <section className={styles.panel}><h2>Export process history</h2><p>{data.history.length} timestamped samples over {days} days. Each row includes data mode, UTC timestamp, metric key, unit and value.</p><button disabled={!data.history.length} onClick={download}>Download {mode} CSV</button></section>}
      </>}
    </>}
  </div>;
}
