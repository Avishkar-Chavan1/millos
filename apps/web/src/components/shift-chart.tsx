"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import styles from "./shift-chart.module.css";

type Shift = { id: string; name: string; started_at: string; ended_at: string };
type Report = { shift: Shift & { timezone: string }; cane_crushed_t: string | null;
  finished_sugar_t: string | null; recorded_downtime_minutes: number | null;
  reported_recovery_percent: string | null; latest_saved_at: string | null; warnings: string[] };

async function get<T>(path: string): Promise<T> {
  const response = await fetch("/api/millos/daily/" + path, { cache: "no-store" });
  if (!response.ok) throw new Error("Could not load the shift chart.");
  return response.json();
}

export function ShiftChart() {
  const [day, setDay] = useState("");
  const [selected, setSelected] = useState("");
  const shifts = useQuery({
    queryKey: ["daily-shifts", day],
    queryFn: () => get<{ day: string; timezone: string; shifts: Shift[] }>("shifts" + (day ? "?day=" + day : "")),
    refetchInterval: 60_000,
  });
  const shift = shifts.data?.shifts.find(item => item.id === selected) ?? shifts.data?.shifts.at(-1);
  const report = useQuery({
    queryKey: ["daily-view", shift?.id],
    queryFn: () => get<Report>("view?shift_id=" + shift!.id),
    enabled: !!shift,
    refetchInterval: 60_000,
  });
  const data = report.data;
  const values = [data?.cane_crushed_t, data?.finished_sugar_t];
  const maximum = Math.max(...values.map(value => value === null || value === undefined ? 0 : Number(value)), 0);
  const format = (value: string) => new Intl.NumberFormat("en-IN", { maximumFractionDigits: 2 }).format(Number(value));
  const time = (value: string) => new Intl.DateTimeFormat("en-IN", {
    dateStyle: "short", timeStyle: "short", timeZone: shifts.data?.timezone,
  }).format(new Date(value));
  return <section className={"content-panel " + styles.chart}>
    <div className="panel-heading"><div><h2>Shift production</h2><p>Saved reports · refreshes every minute</p></div>
      <Link href="/workspace/daily">Daily Mill View</Link></div>
    <div className={styles.filters}>
      <label>Shift start date<input type="date" value={day || shifts.data?.day || ""} onChange={e => { setDay(e.target.value); setSelected(""); }} /></label>
      <label>Shift<select value={shift?.id ?? ""} onChange={e => setSelected(e.target.value)}>
        {!shift && <option value="">No shifts for this date</option>}
        {shifts.data?.shifts.map(item => <option key={item.id} value={item.id}>{item.name} · {time(item.started_at)}</option>)}
      </select></label>
    </div>
    {(shifts.error || report.error) && <p role="alert">Could not load the shift chart.</p>}
    {shifts.isLoading && <p>Loading shift reports…</p>}
    {shifts.isSuccess && !shift && <p>No shift reports for this date. Create a handover to start.</p>}
    {data && <>
      <p>{time(data.shift.started_at)} – {time(data.shift.ended_at)} · {data.shift.timezone}</p>
      <div className={styles.bars} aria-label="Shift production in tonnes">
        {["Cane crushed", "Finished sugar"].map((label, index) => {
          const value = values[index];
          return <div key={label} className={styles.row}><span>{label}</span><div className={styles.track} aria-hidden="true"><div style={{ width: value != null && maximum > 0 ? (Number(value) / maximum * 100) + "%" : "0%" }} /></div><strong>{value != null ? format(value) + " t" : "Not reported"}</strong></div>;
        })}
      </div>
      <p>Reported recovery: {data.reported_recovery_percent === null ? "Unavailable" : format(data.reported_recovery_percent) + "%"} · Recorded downtime: {data.recorded_downtime_minutes === null ? "Not reported" : data.recorded_downtime_minutes + " min"}</p>
      <p>Last reading saved: {data.latest_saved_at ? time(data.latest_saved_at) : "Not reported"} · Last checked: {time(new Date(report.dataUpdatedAt).toISOString())}</p>
      {data.warnings.map((warning, index) => <p key={index}>{warning}</p>)}
      <p>Manual entries. Recovery is a shift indicator; validate definitions with your mill.</p>
    </>}
  </section>;
}
