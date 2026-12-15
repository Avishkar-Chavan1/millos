"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Pause, Play, SkipForward, Database, Download, WifiOff } from "lucide-react";
import styles from "./historical-replay.module.css";

type Metric = { key: string; label: string; unit: string; source_column: string; conversion: string };
type Observation = {
  source_row: number; batch_id: string; source_date: string; biomass_type: string;
  values: Record<string, number | null>; issues: string[]; raw: Record<string, string>;
};
type Dataset = {
  title: string; source_url: string; revision: string; sha256: string; license: string;
  license_url: string; citation: string; description: string; date_basis: string;
  limitations: string; modifications: string; metrics: Metric[]; total_rows: number;
  start_date: string; end_date: string; coverage: Record<string, number>; rows: Observation[];
};
type Settings = { drop_every: number; dry_matter_low: number; dry_matter_high: number };
type ReplayEvent = Observation & { index: number; received_at: string; dropped: boolean; test_alert: boolean; delivery: string };
type Replay = { id: string; mode: string; position: number; total: number; complete: boolean; settings: Settings; events: ReplayEvent[]; received: number; dropped: number };
const sessionKey = ["replay", "latest"];
const fmt = (value: number | null | undefined) => value == null ? "Not reported" : value.toLocaleString("en-IN", { maximumFractionDigits: 3 });

async function request<T>(path: string, body?: unknown, signal?: AbortSignal): Promise<T> {
  const response = await fetch(`/api/millos/replay/${path}`, {
    signal, method: body === undefined ? "GET" : "POST",
    headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!response.ok) {
    const message = response.status === 401 ? "Sign in again to use replay."
      : response.status === 409 ? "Replay state changed. Reload this page before continuing."
      : response.status === 422 ? "Check the test thresholds: lower must be less than upper, between 0 and 100."
      : "Replay service is unavailable. Check the API and apply its database migrations, then retry.";
    throw new Error(message);
  }
  return response.json();
}

function BatchChart({ events, metric, settings }: { events: ReplayEvent[]; metric: Metric; settings: Settings }) {
  const samples = events.filter(e => !e.dropped && e.values[metric.key] != null);
  if (!samples.length) return <p className={styles.empty}>No received measurements for {metric.label.toLowerCase()} yet. Early batches contain missing measurements; use Next batch or Play to continue.</p>;
  const start = Date.parse(events[0].source_date);
  const end = Date.parse(events.at(-1)!.source_date);
  const values = samples.map(s => s.values[metric.key]!);
  const max = metric.key === "dry_matter" ? 100 : Math.max(...values, 1) * 1.1;
  const y = (value: number) => 165 - value / max * 140;
  const x = (at: string) => 50 + (Date.parse(at) - start) / (end - start || 1) * 690;
  return <svg viewBox="0 0 790 205" className={styles.chart} role="img" aria-label={`${metric.label}: ${samples.length} received batch measurements by source date. Values are also listed in the table.`}>
    {metric.key === "dry_matter" && <rect x="50" width="690" y={y(settings.dry_matter_high)} height={y(settings.dry_matter_low) - y(settings.dry_matter_high)} fill="#e9f3ec" />}
    {[0, max / 2, max].map(v => <g key={v}><line x1="50" x2="740" y1={y(v)} y2={y(v)} stroke="#dae4dd" strokeDasharray="4 4" /><text x="42" y={y(v) + 4} textAnchor="end" fontSize="11" fill="#577268">{fmt(v)}</text></g>)}
    {samples.map(s => <circle key={s.source_row} cx={x(s.source_date)} cy={y(s.values[metric.key]!)} r="4" fill={metric.key === "dry_matter" && s.test_alert ? "#b77323" : "#197a5d"}><title>{s.source_date}: {fmt(s.values[metric.key])} {metric.unit}, batch {s.batch_id}</title></circle>)}
    <text x="50" y="196" fontSize="11" fill="#577268">{events[0].source_date}</text><text x="740" y="196" textAnchor="end" fontSize="11" fill="#577268">{events.at(-1)!.source_date}</text>
  </svg>;
}

export function HistoricalReplay() {
  const cache = useQueryClient();
  const [playing, setPlaying] = useState(false);
  const [outage, setOutage] = useState(false);
  const [speed, setSpeed] = useState(5000);
  const [metricKey, setMetricKey] = useState("dry_matter");
  const sourceQuery = useQuery({ queryKey: ["replay", "dataset"], queryFn: ({ signal }) => request<Dataset>("dataset", undefined, signal) });
  const sessionQuery = useQuery({ queryKey: sessionKey, queryFn: ({ signal }) => request<Replay | null>("sessions/latest", undefined, signal) });
  const source = sourceQuery.data;
  const session = sessionQuery.data;
  const create = useMutation({ mutationFn: (settings: Settings) => request<Replay>("sessions", settings), onSuccess: replay => cache.setQueryData(sessionKey, replay) });
  const advance = useMutation({ mutationFn: ({ id, position }: { id: string; position: number }) => request<Replay>(`sessions/${id}/advance`, { expected_position: position }), onSuccess: replay => {
    cache.setQueryData(sessionKey, replay);
    if (replay.complete) setPlaying(false);
  }, onError: () => setPlaying(false) });
  const advanceStep = advance.mutate;
  const sessionId = session?.id;
  const position = session?.position;
  const complete = session?.complete;
  useEffect(() => {
    if (!playing || outage || complete || !sessionId || position == null || advance.isPending) return;
    const timer = setTimeout(() => advanceStep({ id: sessionId, position }), speed);
    return () => clearTimeout(timer);
  }, [playing, outage, complete, sessionId, position, advance.isPending, advanceStep, speed]);
  useEffect(() => {
    const pauseWhenHidden = () => { if (document.hidden) setPlaying(false); };
    document.addEventListener("visibilitychange", pauseWhenHidden);
    return () => document.removeEventListener("visibilitychange", pauseWhenHidden);
  }, []);
  const latest = session?.events.at(-1);
  const metric = source?.metrics.find(m => m.key === metricKey) ?? source?.metrics[0];
  const error = sourceQuery.error ?? sessionQuery.error ?? create.error ?? advance.error;
  const busy = create.isPending || advance.isPending;
  function exportReplay() {
    if (!session || !source) return;
    const { rows: _rows, ...provenance } = source;
    void _rows;
    const blob = new Blob([JSON.stringify({ source: provenance, replay: session }, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a"); a.href = url; a.download = "millos-historical-batch-replay.json"; a.click(); URL.revokeObjectURL(url);
  }
  return <main className={styles.page}>
    <header className={styles.heading}><div><span className={styles.eyebrow}>PUBLIC DATA LAB</span><h1>Historical replay</h1><p>Explore real batch observations and test how MillOS handles data delivery.</p></div><Link href="/workspace">Plant Overview →</Link></header>
    <div className={styles.banner}><Database size={19} /><div><b>HISTORICAL REPLAY — NOT LIVE PLANT DATA</b><p>Bagasse-to-ethanol biorefinery records. Original source dates stay intact. No readings are written to your mill’s production records.</p></div></div>
    {(sourceQuery.isPending || sessionQuery.isPending) && <p role="status">Loading source and replay session…</p>}
    {error && <div className={styles.error} role="alert">{error.message} <button onClick={() => { sourceQuery.refetch(); sessionQuery.refetch(); create.reset(); advance.reset(); }}>Retry connection</button></div>}
    {source && <>
      <section className={styles.panel}><div className={styles.sectionTitle}><div><h2>{source.title}</h2><p>{source.start_date} to {source.end_date} · {source.total_rows} dated batch records</p></div><a href={source.source_url} target="_blank" rel="noreferrer">View original CSV ↗</a></div><p>{source.description}</p>
        <div className={styles.coverage}>{source.metrics.map(m => <div key={m.key}><strong>{source.coverage[m.key]} / {source.total_rows}</strong><span>{m.label} available</span></div>)}</div>
        <details><summary>Source, licence and import rules</summary><p>{source.citation}</p><p><a href={source.license_url} target="_blank" rel="noreferrer">{source.license}</a>. {source.modifications}</p><p>{source.date_basis}</p><p>{source.limitations}</p><div className={styles.tableWrap}><table><thead><tr><th>Source column</th><th>Display metric</th><th>Conversion</th></tr></thead><tbody>{source.metrics.map(m => <tr key={m.key}><td>{m.source_column}</td><td>{m.label} ({m.unit})</td><td>{m.conversion}</td></tr>)}</tbody></table></div><p className={styles.hash}>Source revision: {source.revision}<br />Canonical CSV SHA-256: {source.sha256}</p></details>
      </section>
      <section className={styles.panel}><h2>Set up a replay</h2><p>Playback delivers one dated batch per step. It does not recreate the original sampling interval. Settings apply only to a new replay.</p><form className={styles.setup} onSubmit={event => {
        event.preventDefault(); setPlaying(false); setOutage(false); advance.reset();
        const form = new FormData(event.currentTarget);
        create.mutate({ drop_every: Number(form.get("drop_every")), dry_matter_low: Number(form.get("low")), dry_matter_high: Number(form.get("high")) });
      }}><label>Missing-delivery test<select name="drop_every" defaultValue="0"><option value="0">Deliver every batch</option><option value="5">Drop every fifth batch</option></select></label><label>Dry matter lower test limit (%)<input name="low" type="number" min="0" max="100" step="any" required defaultValue="40" /></label><label>Dry matter upper test limit (%)<input name="high" type="number" min="0" max="100" step="any" required defaultValue="65" /></label><button disabled={busy || sessionQuery.isPending}>{create.isPending ? "Creating…" : "Create replay"}</button></form><p className={styles.note}>These are demonstration alert limits, not recommended plant operating limits. Starting a new replay preserves previous runs in the database.</p></section>
      {session && <>
        <section className={styles.panel}><div className={styles.sectionTitle}><div><h2>Playback</h2><p data-testid="replay-progress">{session.position} / {session.total} batches processed · {session.received} received · {session.dropped} test drops</p></div><span className={outage ? styles.amber : styles.status} role="status">{session.complete ? "Complete" : outage ? "Test outage" : playing ? "Playing" : "Paused"}</span></div>
          <progress aria-label="Replay progress" value={session.position} max={session.total} />
          <div className={styles.controls}><button disabled={busy || session.complete || outage} onClick={() => setPlaying(p => !p)}>{playing ? <Pause size={16} /> : <Play size={16} />}{playing ? "Pause" : "Play"}</button><button disabled={busy || playing || session.complete || outage} onClick={() => advance.mutate({ id: session.id, position: session.position })}><SkipForward size={16} />Next batch</button><label>Playback interval<select aria-label="Playback interval" value={speed} onChange={e => setSpeed(Number(e.target.value))}><option value={5000}>5 seconds per batch</option><option value={1000}>1 second per batch</option></select></label><button disabled={busy || session.complete} aria-pressed={outage} onClick={() => setOutage(v => !v)}><WifiOff size={16} />{outage ? "Restore delivery" : "Simulate outage"}</button><button disabled={!session.position} onClick={exportReplay}><Download size={16} />Export replay</button></div>
          <p className={styles.note}>Playback runs while this page is active. Reloading pauses it and restores the saved position. Test dry-matter range: {session.settings.dry_matter_low}–{session.settings.dry_matter_high}%. {session.settings.drop_every ? "Every fifth delivery is intentionally dropped." : "No delivery drops configured."}</p>
          {outage && <p className={styles.notice}>Delivery is suspended locally. No API steps are sent. Restore delivery to continue from the saved position; this tests a pause in delivery, not a physical gateway outage.</p>}
          {latest && <div className={styles.latest}><div><span>Latest processed batch</span><b>{latest.batch_id}</b><small>Source date {latest.source_date} · CSV row {latest.source_row}</small></div><div><span>Replay receipt (UTC)</span><b>{latest.received_at.replace("T", " ").slice(0, 19)}</b><small>{latest.delivery}</small></div></div>}
        </section>
        <div className={styles.cards}>{source.metrics.map(m => <article key={m.key}><span>{m.label}</span><strong>{fmt(latest?.values[m.key])}</strong><small>{m.unit} · {latest?.dropped ? "Test delivery dropped" : "Latest batch only; no carry-forward"}</small></article>)}</div>
        {latest?.test_alert && <p className={styles.notice} role="alert">Test threshold alert: dry matter {fmt(latest.values.dry_matter)}% is outside {session.settings.dry_matter_low}–{session.settings.dry_matter_high}%. This is a historical observation under your replay limits.</p>}
        {latest?.issues.length ? <p className={styles.note}>Source quality: {latest.issues.join("; ")}. Original cells remain available below.</p> : null}
        <section className={styles.panel}><div className={styles.sectionTitle}><div><h2>Received batch measurements</h2><p>Dots represent individual batches. Missing and dropped values are omitted; no interpolation.</p></div><label>Chart metric<select aria-label="Chart metric" value={metricKey} onChange={e => setMetricKey(e.target.value)}>{source.metrics.map(m => <option key={m.key} value={m.key}>{m.label} ({m.unit})</option>)}</select></label></div>{metric && <BatchChart events={session.events} metric={metric} settings={session.settings} />}<p className={styles.note}>The shaded band on the dry-matter chart shows your test limits. Source dates are batch-log dates, not sensor timestamps.</p></section>
        <section className={styles.panel}><h2>Delivery log & original values</h2><p>Each record keeps its source row, original date cells and replay receipt time. Whole-mill balances are unavailable for this dataset.</p><div className={styles.tableWrap}><table><thead><tr><th>Source date / batch</th><th>Density (kg/m³)</th><th>Dry matter (%)</th><th>Dry feed (kg/h)</th><th>Delivery</th><th>Source audit</th></tr></thead><tbody>{session.events.map(e => <tr key={e.index}><td>{e.source_date}<small>{e.batch_id} · {e.biomass_type}</small></td><td>{fmt(e.values.bulk_density)}</td><td>{fmt(e.values.dry_matter)}</td><td>{fmt(e.values.dry_feed_rate)}</td><td>{e.delivery}{e.test_alert && <small className={styles.amber}>Test threshold alert</small>}</td><td><details><summary>Source row {e.source_row}</summary><dl>{Object.entries(e.raw).map(([key, value]) => <div key={key}><dt>{key}</dt><dd>{value}</dd></div>)}</dl><p>Receipt: {e.received_at}</p></details></td></tr>)}</tbody></table></div>{!session.position && <p className={styles.empty}>Press Next batch or Play to begin. Early source records have no measured values.</p>}</section>
      </>}
    </>}
  </main>;
}
