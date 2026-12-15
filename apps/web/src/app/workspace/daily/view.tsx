"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useMillRole } from "@/components/app-shell";
import styles from "./daily.module.css";

type Shift = { id: string; name: string; started_at: string; ended_at: string };
type Stage = { key: string; label: string; metric_key: string; value: string | null; unit: string; source: string | null; event_at: string | null; approval_status: string | null; notes: string | null };
type Event = { id: string; category: string; status: string; started_at: string; ended_at: string | null; minutes_in_window: number | null; equipment_name: string | null; equipment_id: string | null; handover_action: string | null; handover_id: string | null; notes: string };
type View = { shift: Shift & { timezone: string; summary: string; pending_actions: string; is_synthetic: boolean }; stages: Stage[]; breakdowns: Event[]; warnings: string[]; latest_saved_at: string | null; cane_crushed_t: string | null; finished_sugar_t: string | null; reported_recovery_percent: string | null; recorded_downtime_minutes: number | null };

const labels: Record<string, string> = {
  intake: "Cane received", extraction: "Cane crushed", clarification: "Clear juice pH",
  evaporation: "Syrup concentration", crystallization: "Pan strikes", centrifugation: "Centrifuge cycles", packing: "Finished sugar",
};
const number = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 6 });
function reading(value: string | number | null, unit: string) {
  return value === null ? "Not reported" : number.format(Number(value)) + " " + unit;
}
function local(value: string, zone: string) {
  return new Intl.DateTimeFormat("en-IN", { timeZone: zone, dateStyle: "short", timeStyle: "short" }).format(new Date(value));
}
async function request<T>(path: string, data?: unknown): Promise<T> {
  const response = await fetch("/api/millos/daily/" + path, data ? {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data),
  } : { cache: "no-store" });
  const body = await response.json();
  if (!response.ok) throw new Error(typeof body.detail === "string" ? body.detail : body.detail?.[0]?.msg ?? body.error ?? "Could not load this report.");
  return body;
}

export default function DailyView({ initialDay, initialShift }: { initialDay: string; initialShift: string }) {
  const [day, setDay] = useState(initialDay);
  const [selection, setSelection] = useState(initialShift);
  const list = useQuery({ queryKey: ["daily-shifts", day], queryFn: () => request<{ day: string; timezone: string; shifts: Shift[] }>("shifts" + (day ? "?day=" + encodeURIComponent(day) : "")) });
  const options = list.data?.shifts ?? [];
  const shift = options.find(s => s.id === selection) ?? options[0];
  const view = useQuery({ queryKey: ["daily-view", shift?.id], enabled: !!shift, queryFn: () => request<View>("view?shift_id=" + shift!.id) });
  function filter(date: string, id: string) {
    setDay(date); setSelection(id);
    window.history.replaceState(null, "", "?" + new URLSearchParams({ day: date, shift: id }));
  }
  return <main className={styles.view}>
    <header><div className="eyebrow">Mill operations</div><h1 className="page-title">Daily Mill View</h1><p className="page-subtitle">Shift performance, interruptions and next-shift work.</p></header>
    <section className={styles.filters} aria-label="Shift filters">
      <label>Shift start date<input type="date" value={day || list.data?.day || ""} onChange={e => filter(e.target.value, "")} /></label>
      <label>Shift<select value={shift?.id ?? ""} onChange={e => filter(list.data!.day, e.target.value)} disabled={!options.length}>
        {!options.length && <option>No shift selected</option>}{options.map(s => <option key={s.id} value={s.id}>{s.name} · {local(s.started_at, list.data!.timezone)}</option>)}</select></label>
    </section>
    {(list.isLoading || view.isLoading) && <p role="status">Loading saved report…</p>}
    {(list.error || view.error) && <p role="alert">{(list.error || view.error)?.message}</p>}
    {list.isSuccess && !options.length && <section className={styles.panel}>No saved shifts start on this date. <Link href="/workspace/handovers">Create a shift handover</Link></section>}
    {view.data && <Report key={view.data.shift.id} data={view.data} />}
  </main>;
}

function Report({ data }: { data: View }) {
  const [key, setKey] = useState("extraction");
  const stage = data.stages.find(s => s.key === key)!;
  const role = useMillRole();
  const canEnter = ["mill_owner", "factory_manager", "department_manager", "chief_engineer", "engineer", "operator"].includes(role ?? "");
  const { shift } = data;
  const totals = [
    ["Cane crushed", reading(data.cane_crushed_t, "t")], ["Finished sugar", reading(data.finished_sugar_t, "t")],
    ["Reported recovery", data.reported_recovery_percent === null ? "Unavailable" : reading(data.reported_recovery_percent, "%")],
    ["Recorded downtime", reading(data.recorded_downtime_minutes, "min")],
  ];
  return <>
    <p>{shift.is_synthetic && <strong>Synthetic demo · </strong>}{local(shift.started_at, shift.timezone)} – {local(shift.ended_at, shift.timezone)} · {shift.timezone}</p>
    {new Date(shift.ended_at).getTime() - new Date(shift.started_at).getTime() < 60 * 60 * 1000 && <p className={styles.notice}>This shift is shorter than one hour. Check the start and end times in the shift handover.</p>}
    <section aria-label="Shift totals" className={styles.cards}>{totals.map(([label, value]) => <article key={label}><h2>{label}</h2><strong>{value}</strong></article>)}</section>
    <small>Recovery uses finished sugar divided by cane crushed for this window. This is a shift indicator only.</small>
    <small>{data.latest_saved_at ? "Latest reading saved " + local(data.latest_saved_at, shift.timezone) : "No stage readings saved"}. Manual reporting.</small>
    {!data.latest_saved_at && <p className={styles.notice}>Select a process stage below and save a reading within this shift’s time window. The cards update when the relevant readings are entered.</p>}
    <section className={styles.panel}><h2>Process flow</h2><div className={styles.flow}>{data.stages.map(s => <button key={s.key} aria-pressed={key === s.key} onClick={() => setKey(s.key)}>{s.label}<b>{reading(s.value, s.unit)}</b></button>)}</div>
      <div aria-live="polite"><h3>{labels[key]}</h3><p>{reading(stage.value, stage.unit)}{stage.event_at && " · " + stage.source + " · " + (stage.notes === "Shift total attributed to shift start; not a measurement time." ? "Shift start reference " : "Recorded time ") + local(stage.event_at, shift.timezone) + " · " + stage.approval_status}</p></div>
      {canEnter && <Entry key={key} stage={stage} shift={shift} />}
    </section>
    <section className={styles.panel}><h2>Downtime</h2><p>Completed intervals count once where they overlap.</p>
      {!data.breakdowns.length && <p>No timed breakdowns recorded for this window.</p>}
      {data.breakdowns.map(b => <details key={b.id}><summary>{b.category} · {reading(b.minutes_in_window, "min")}</summary>
        <p>{local(b.started_at, shift.timezone)} – {b.ended_at ? local(b.ended_at, shift.timezone) : "End not reported"}</p>
        <p><b>Breakdown status</b> · {b.status} · {b.notes}</p>
        <p><b>Equipment</b> · {b.equipment_name ?? "Unlinked"}</p>
        <p><b>Handover action</b> · {b.handover_action ?? "Unlinked"}</p>
        <nav><Link href={recordLink("breakdowns", b.id)}>Open breakdown</Link> {b.equipment_id && <Link href={recordLink("equipment", b.equipment_id)}>Open equipment</Link>} {b.handover_id && <Link href={recordLink("handovers", b.handover_id)}>Open handover</Link>}</nav>
      </details>)}
    </section>
    <section className={styles.panel}><h2>Next shift</h2><p>{shift.summary}</p><h3>Pending actions</h3><p>{shift.pending_actions || "Not reported"}</p></section>
    {data.warnings.length > 0 && <aside><h3>Reporting notes</h3><ul>{data.warnings.map((w,i) => <li key={i}>{w}</li>)}</ul></aside>}
  </>;
}

function recordLink(module: string, id: string) {
  return "/workspace/" + module + "?record=" + id + "#record-" + id;
}

function Entry({ stage, shift }: { stage: Stage; shift: View["shift"] }) {
  const cache = useQueryClient();
  const isSpot = stage.key === "clarification" || stage.key === "evaporation";
  const start = new Date(shift.started_at).getTime();
  const end = new Date(shift.ended_at).getTime();
  const timeOptions: string[] = [];
  if (isSpot && end - start <= 48 * 60 * 60 * 1000) {
    for (let timestamp = start; timestamp < end; timestamp += 60_000) {
      timeOptions.push(new Date(timestamp).toISOString());
    }
  }
  const save = useMutation({
    mutationFn: (data: unknown) => request("readings", data),
    onSuccess: () => Promise.all([["daily-view", shift.id], ["production-records"], ["dashboard"]].map(queryKey => cache.invalidateQueries({ queryKey }))),
  });
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    save.mutate({ shift_id: shift.id, metric_key: stage.metric_key, value: fields.get("value"), event_at: isSpot ? fields.get("at") : shift.started_at, notes: isSpot ? null : "Shift total attributed to shift start; not a measurement time." });
  }
  return <form onSubmit={submit} className={styles.filters}>
    <p>Enter the reported shift total for tonnes and counts, or a spot reading for pH and °Bx. The latest saved value is displayed.</p>
    <label>{labels[stage.key]} ({stage.unit})<input required name="value" type="number" min="0" step={stage.unit === "count" ? "1" : "0.000001"} /></label>
    {isSpot ? timeOptions.length > 0 ? <label>Reading time ({shift.timezone})<select name="at" required defaultValue=""><option value="" disabled>Select reading time</option>{timeOptions.map(time => <option key={time} value={time}>{local(time, shift.timezone)}</option>)}</select></label> : <p role="alert">This shift exceeds 48 hours. Enter the reading through Production with its full timestamp.</p> : <p>Assigned to {shift.name}. The shift start is recorded for attribution.</p>}
    <button className="button button-green" disabled={save.isPending || (isSpot && !timeOptions.length)}>Save reading</button>
    {save.isSuccess && <span role="status">Reading saved.</span>}{save.error && <span role="alert">{save.error.message}</span>}
  </form>;
}
