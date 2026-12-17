"use client";

import Link from "next/link";
import { useRef, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowDownToLine, ArrowLeft, ArrowRight, Check, CheckCircle2, ChevronDown, CircleAlert, Clock3, FileSpreadsheet, FileUp, HelpCircle, PlugZap, Plus, ShieldCheck, Upload, X } from "lucide-react";
import { useMillRole } from "./app-shell";
import s from "./data-connections.module.css";

type Metric = { key: string; label: string; unit: string };
type Mapping = { column: string; metric_key: string; unit: string };
type Issue = { row: number; message: string; column?: string; value?: string; code?: string };
type Preview = { id: string; count: number; errors: Issue[]; server_time: string; rows: { event_at: string; metric_key: string; value: number; unit: string }[] };
type Device = { id: string; name: string; mode: string; metric_keys: string[]; revoked: boolean; last_seen: string | null };
type ImportLog = { id: string; filename: string; count: number; errors: number; created_at: string; result: { inserted: number; duplicates: number } | null };
type Credential = { metric_keys: string[]; id: string; tenant_id: string; token: string; mode: string };
type FileData = { filename: string; content: string; rowCount: number; size: number };
type LongMapping = { metric_column: string; value_column: string; unit_column: string };

async function api<T>(path: string, body?: unknown): Promise<T> {
  const response = await fetch(`/api/millos/${path}`, body === undefined ? undefined : {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  });
  const data = await response.json();
  if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : data.error ?? `Request failed (${response.status}). Check the selected columns and try again.`);
  return data;
}

function download(name: string, text: string, type = "text/plain") {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const a = document.createElement("a");
  a.href = url; a.download = name; a.click(); URL.revokeObjectURL(url);
}

function countLabel(count: number, noun: string) { return `${count.toLocaleString("en-IN")} ${noun}${count === 1 ? "" : "s"}`; }
function utc(at: string) { return at.endsWith("Z") || /[+-]\d\d:\d\d$/.test(at) ? at : `${at}Z`; }
function stamp(at: string | null) {
  return at ? new Date(utc(at)).toLocaleString("en-IN", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit", hour12: false }) : "No delivery yet";
}
function Columns({ label, value, headers, onChange }: { label: string; value: string; headers: string[]; onChange: (value: string) => void }) {
  return <label className={s.field}>{label}<select value={value} onChange={e => onChange(e.target.value)}><option value="">Select column</option>{headers.map(h => <option key={h}>{h}</option>)}</select></label>;
}

export function DataConnections({ initialTab = "imports" }: { initialTab?: "imports" | "gateways" }) {
  const cache = useQueryClient();
  const admin = ["mill_owner", "factory_manager"].includes(useMillRole() ?? "");
  const [tab, setTab] = useState<"imports" | "gateways">(initialTab);
  const catalog = useQuery({ queryKey: ["connection-catalog"], queryFn: () => api<Metric[]>("connections/catalog") });
  const devices = useQuery({ queryKey: ["gateways"], queryFn: () => api<Device[]>("connections/gateways"), refetchInterval: tab === "gateways" ? 5000 : false });
  const imports = useQuery({ queryKey: ["imports"], queryFn: () => api<ImportLog[]>("connections/imports") });
  const test = useQuery({ queryKey: ["process", "test"], queryFn: () => api<{ latest: { values: Record<string, number | null> }; statuses: Record<string, { quality: string; stale: boolean }> }>("process/view?mode=test&days=1"), enabled: tab === "gateways", refetchInterval: tab === "gateways" ? 5000 : false });
  const input = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<FileData | null>(null);
  const [headers, setHeaders] = useState<string[]>([]);
  const [timestampColumn, setTimestampColumn] = useState("");
  const [offset, setOffset] = useState(330);
  const [layout, setLayout] = useState("long");
  const [long, setLong] = useState<LongMapping>({ metric_column: "metric_key", value_column: "value", unit_column: "unit" });
  const [mapping, setMapping] = useState<Mapping[]>([]);
  const [preview, setPreview] = useState<Preview | null>(null);
  const [showIssues, setShowIssues] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [credential, setCredential] = useState<Credential | null>(null);
  const [addingGateway, setAddingGateway] = useState(false);
  const [deviceKeys, setDeviceKeys] = useState(["cane_rate", "steam_pressure", "power_generated"]);
  const [metricSearch, setMetricSearch] = useState("");
  const metrics = catalog.data ?? [];
  const activeDevices = devices.data?.filter(d => !d.revoked) ?? [];
  const futureIssues = preview?.errors.filter(e => e.code === "future_timestamp") ?? [];
  const step = preview ? 3 : file ? 2 : 1;

  async function action(fn: () => Promise<void>) {
    setBusy(true); setError(""); setMessage("");
    try { await fn(); } catch (e) { setError(e instanceof Error ? e.message : "Request failed"); } finally { setBusy(false); }
  }
  function invalidatePreview() { setPreview(null); setMessage(""); }
  function clearFile() {
    setFile(null); setHeaders([]); setPreview(null); setError("");
    if (input.current) input.current.value = "";
  }
  function loadFile(selected: File) {
    if (!admin || busy) return;
    clearFile();
    void action(async () => {
      if (selected.size > 2000000) throw new Error("This file is too large. Choose a CSV or XLSX smaller than 2 MB.");
      const content = await new Promise<string>((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(String(reader.result).split(",")[1]);
        reader.onerror = () => reject(new Error("Could not read this file. Please select it again."));
        reader.readAsDataURL(selected);
      });
      const payload = { filename: selected.name, content };
      const info = await api<{ headers: string[]; row_count: number }>("connections/inspect", payload);
      const find = (names: string[]) => info.headers.find(h => names.includes(h.toLowerCase())) ?? "";
      const detected = { metric_column: find(["metric_key", "metric"]), value_column: find(["value", "reading"]), unit_column: find(["unit", "units"]) };
      setFile({ ...payload, rowCount: info.row_count, size: selected.size });
      setHeaders(info.headers); setTimestampColumn(find(["timestamp", "event_at", "time", "date", "timestamp_utc"]) || info.headers[0]);
      setLong(detected); setLayout(detected.metric_column && detected.value_column && detected.unit_column ? "long" : "wide");
      setMapping([]); setShowIssues(false);
    });
  }
  function validate() {
    if (!file) return;
    void action(async () => {
      const result = await api<Preview>("connections/imports/preview", { filename: file.filename, content: file.content, timestamp_column: timestampColumn, utc_offset_minutes: offset, ...long, columns: layout === "wide" ? mapping : [] });
      setPreview(result); setShowIssues(false);
      await cache.invalidateQueries({ queryKey: ["imports"] });
    });
  }
  function gatewayStatus(d: Device) {
    if (d.revoked) return "Revoked";
    if (!d.last_seen) return "Awaiting data";
    return devices.dataUpdatedAt - Date.parse(utc(d.last_seen)) > 60000 ? "Offline" : "Receiving";
  }
  const mappingReady = timestampColumn && (layout === "wide" ? mapping.length > 0 : Object.values(long).every(Boolean));

  return <div className={s.page}>
    <header className={s.header}>
      <div><h1>{initialTab === "gateways" ? "Integrations" : "Data connections"}</h1><p>Manage the data behind your plant dashboard.</p></div>
      <Link className={s.secondary} href="/workspace">View plant <ArrowRight size={15} /></Link>
    </header>
    <div className={s.tabs} role="tablist" aria-label="Data connection type" onKeyDown={e => {
      if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(e.key)) return;
      e.preventDefault();
      const next = e.key === "Home" ? "imports" : e.key === "End" ? "gateways" : tab === "imports" ? "gateways" : "imports";
      setTab(next); document.getElementById(`${next}-tab`)?.focus();
    }}>
      <button role="tab" id="imports-tab" tabIndex={tab === "imports" ? 0 : -1} aria-controls="imports-panel" aria-selected={tab === "imports"} onClick={() => setTab("imports")}><FileSpreadsheet size={16} /> File imports</button>
      <button role="tab" id="gateways-tab" tabIndex={tab === "gateways" ? 0 : -1} aria-controls="gateways-panel" aria-selected={tab === "gateways"} onClick={() => setTab("gateways")}><PlugZap size={16} /> MillOS Edge <span>{activeDevices.length}</span></button>
    </div>
    {(catalog.isError || devices.isError || imports.isError || (tab === "gateways" && test.isError)) && <div role="alert" className={s.noticeError}><CircleAlert size={17} /><span>Connection data is unavailable. Please try again.</span><button onClick={() => { void catalog.refetch(); void devices.refetch(); void imports.refetch(); void test.refetch(); }}>Retry</button></div>}
    {!admin && <div className={s.notice}><ShieldCheck size={17} /><span>You have view access. Ask a mill owner or factory manager to manage connections.</span></div>}
    {error && <div role="alert" className={s.noticeError}><CircleAlert size={17} /><span>{error}</span><button aria-label="Dismiss error" onClick={() => setError("")}><X size={15} /></button></div>}
    {message && <div role="status" className={s.noticeSuccess}><CheckCircle2 size={17} /><span>{message}</span><button aria-label="Dismiss notification" onClick={() => setMessage("")}><X size={15} /></button></div>}

    <div id="imports-panel" role="tabpanel" aria-labelledby="imports-tab" hidden={tab !== "imports"}>
      <div className={s.importGrid}>
        <section className={s.panel} aria-label="Import process readings">
          <div className={s.panelHeading}><div><h2>Import readings</h2><p>Upload a file, check the columns, then review your data.</p></div><span className={s.formatBadge}>CSV / XLSX</span></div>
          <ol className={s.steps} aria-label="Import progress">{["Upload file", "Match columns", "Review & import"].map((name, i) => <li key={name} className={step === i + 1 ? s.currentStep : step > i + 1 ? s.doneStep : ""} aria-current={step === i + 1 ? "step" : undefined}><span>{step > i + 1 ? <Check size={12} /> : i + 1}</span>{name}</li>)}</ol>
          <input ref={input} type="file" className={s.srOnly} aria-label="Choose readings file" accept=".csv,.xlsx" disabled={!admin || busy} onChange={e => { const selected = e.target.files?.[0]; if (selected) loadFile(selected); }} />
          {!file ? <div className={`${s.dropzone} ${dragging ? s.dragging : ""}`} onDragOver={e => { e.preventDefault(); setDragging(true); }} onDragLeave={() => setDragging(false)} onDrop={e => { e.preventDefault(); setDragging(false); const selected = e.dataTransfer.files[0]; if (selected) loadFile(selected); }}>
            <div className={s.uploadIcon}><FileUp size={25} strokeWidth={1.5} /></div><h3>{busy ? "Reading your file…" : "Drop your readings file here"}</h3><p>CSV or Excel · up to 2 MB</p>
            <button className={s.primary} disabled={!admin || busy} onClick={() => input.current?.click()}><Upload size={14} /> Browse files</button>
            <span className={s.dropHint}>Your data is only saved after you confirm.</span>
          </div> : <>
            <div className={s.fileStrip}><div className={s.fileIcon}><FileSpreadsheet size={21} /></div><div><b title={file.filename}>{file.filename}</b><span>{countLabel(file.rowCount, "row")} · {(file.size / 1024).toFixed(1)} KB</span></div><button className={s.textButton} disabled={busy} onClick={() => input.current?.click()}>Replace file</button><button className={s.iconButton} aria-label="Remove file" disabled={busy} onClick={clearFile}><X size={16} /></button></div>
            {!preview ? <div className={s.mappingBody}>
              <div className={s.sectionLabel}>Column mapping<span>Check the fields detected in your file</span></div>
              <fieldset className={s.fields} disabled={busy || !admin}>
                <div className={s.twoColumns}><label className={s.field}>File layout<select value={layout} onChange={e => { setLayout(e.target.value); invalidatePreview(); }}><option value="long">One measurement per row</option><option value="wide">One metric per column</option></select></label><Columns label="Timestamp column" value={timestampColumn} headers={headers} onChange={value => { setTimestampColumn(value); invalidatePreview(); }} /></div>
                {layout === "long" ? <div className={s.threeColumns}>{(["metric_column", "value_column", "unit_column"] as const).map((key, i) => <Columns key={key} label={["Metric column", "Value column", "Unit column"][i]} value={long[key]} headers={headers} onChange={value => { setLong({ ...long, [key]: value }); invalidatePreview(); }} />)}</div> : <div className={s.wideMappings}>
                  <div className={s.mappingHead}><span>File column</span><span>MillOS measurement</span><span>Source unit</span></div>
                  {headers.filter(h => h !== timestampColumn).map(column => { const entry = mapping.find(m => m.column === column); return <div className={s.mappingRow} key={column}><b>{column}</b><select aria-label={`${column} metric`} value={entry?.metric_key ?? ""} onChange={e => { const metric = metrics.find(m => m.key === e.target.value); setMapping([...mapping.filter(m => m.column !== column), ...(metric ? [{ column, metric_key: metric.key, unit: metric.unit }] : [])]); invalidatePreview(); }}><option value="">Skip this column</option>{metrics.map(m => <option key={m.key} value={m.key}>{m.label}</option>)}</select><input aria-label={`${column} unit`} disabled={!entry} placeholder="—" value={entry?.unit ?? ""} onChange={e => { setMapping(mapping.map(m => m.column === column ? { ...m, unit: e.target.value } : m)); invalidatePreview(); }} /></div>; })}
                </div>}
                <details className={s.settings}><summary><Clock3 size={14} /> Time & unit settings <ChevronDown size={13} /></summary><div className={s.settingContents}><label className={s.field}>UTC offset in minutes<input type="number" min={-720} max={840} value={offset} onChange={e => { setOffset(Number(e.target.value)); invalidatePreview(); }} /></label><p>Only used when a timestamp has no timezone. India is +330. A trailing <code>Z</code> means UTC and keeps its original time.</p></div><p>Conversions: kg/h → t/h, kW → MW, kPa → bar. Other units must match the measurement.</p></details>
              </fieldset>
              <div className={s.actionBar}><span><ShieldCheck size={14} /> Preview before saving</span><button className={s.primary} disabled={busy || !admin || !mappingReady} onClick={validate}>{busy ? "Checking file…" : "Validate and preview"}<ArrowRight size={14} /></button></div>
            </div> : <div className={s.previewBody}>
              <div className={s.reviewHeading}><div><h3>Review readings</h3><p>{countLabel(preview.count, "valid measurement")} · {countLabel(preview.errors.length, "issue")}</p></div><span className={preview.errors.length ? s.badgeWarning : s.badgeSuccess}>{preview.errors.length ? "Needs correction" : "Ready to import"}</span></div>
              {preview.errors.length > 0 && <div className={s.issueBox}>
                <div className={s.issueHeading} role="alert"><CircleAlert size={17} /><div><b>{futureIssues.length ? `${countLabel(futureIssues.length, "reading")} ${futureIssues.length === 1 ? "has a future timestamp" : "have future timestamps"}` : "Some readings need attention"}</b><p>{futureIssues.length ? "These dates are ahead of the server clock. Check the times in your file; Z means UTC, not local time." : "Correct the rows below and upload the file again. Nothing has been imported."}</p>{futureIssues.length > 0 && <p className={s.serverTime}>Server time at validation: {new Date(preview.server_time).toLocaleString("en-IN", { timeZoneName: "short", hour12: false })} · five-minute tolerance</p>}</div></div>
                <div className={s.tableWrap}><table className={s.issueTable}><thead><tr><th>Row</th><th>What to correct</th></tr></thead><tbody>{preview.errors.slice(0, showIssues ? undefined : 5).map((issue, i) => <tr key={i}><td>{issue.row}</td><td>{issue.value && <code>{issue.column}: {issue.value}</code>}<span>{issue.message}</span></td></tr>)}</tbody></table></div>
                {preview.errors.length > 5 && <button className={s.textButton} onClick={() => setShowIssues(!showIssues)}>{showIssues ? "Show fewer issues" : `View all ${preview.errors.length} issues`}<ChevronDown size={13} /></button>}
              </div>}
              <div className={s.tableCaption}><b>Validated readings</b><span>UTC · first {preview.rows.length} shown</span></div>
              <div className={s.tableWrap}><table><thead><tr><th>Timestamp (UTC)</th><th>Measurement</th><th className={s.numeric}>Value</th><th>Unit</th></tr></thead><tbody>{preview.rows.map((r, i) => <tr key={i}><td className={s.mono}>{r.event_at.replace("T", " ").replace(/(?:Z|\+00:00)$/, "")}</td><td>{metrics.find(m => m.key === r.metric_key)?.label ?? r.metric_key}</td><td className={s.numeric}>{r.value.toLocaleString("en-IN")}</td><td>{r.unit}</td></tr>)}{!preview.rows.length && <tr><td colSpan={4} className={s.emptyCell}>No valid readings to display.</td></tr>}</tbody></table></div>
              <div className={s.actionBar}><button className={s.textButton} disabled={busy} onClick={() => setPreview(null)}><ArrowLeft size={14} /> Back to columns</button><button className={s.primary} disabled={busy || !admin || preview.errors.length > 0} onClick={() => void action(async () => { const result = await api<{ inserted: number; duplicates: number }>(`connections/imports/${preview.id}/commit`, {}); clearFile(); setMessage(`Import complete: ${result.inserted} saved, ${result.duplicates} duplicates skipped.`); await cache.invalidateQueries({ queryKey: ["imports"] }); await cache.invalidateQueries({ queryKey: ["process"] }); })}>{busy ? "Importing…" : "Confirm import to recorded data"}<Check size={14} /></button></div>
            </div>}
          </>}
          {!file && <div className={s.templateBar}><span>Need the right format?</span><button className={s.textButton} disabled={busy} onClick={() => void action(async () => { const sample = await api<{ filename: string; csv: string }>("connections/template"); download(sample.filename, sample.csv, "text/csv"); })}><ArrowDownToLine size={14} /> Download sample CSV</button></div>}
        </section>

        <aside className={s.guide}>
          <div className={s.guideTitle}><HelpCircle size={16} /><h2>Before you import</h2></div>
          <div className={s.guideItem}><span>01</span><div><h3>Use recorded times</h3><p>Dates must represent readings already taken. Future readings need correction.</p></div></div>
          <div className={s.guideItem}><span>02</span><div><h3>Check your units</h3><p>Upload rates and measurements, such as t/h or MW. Shift totals belong in Production.</p></div></div>
          <div className={s.guideItem}><span>03</span><div><h3>Keep the source intact</h3><p>Blank values and formulas are flagged. Exact duplicates are skipped when you import.</p></div></div>
          <details className={s.reference}><summary>Supported measurements <ChevronDown size={13} /></summary><div>{metrics.map(m => <p key={m.key}><b>{m.label}<span>{m.unit}</span></b><code>{m.key}</code></p>)}</div></details>
          <p className={s.guideFoot}>Excel: first worksheet only.<br />Up to 5,000 rows per file.</p>
        </aside>
      </div>
      <section className={`${s.panel} ${s.history}`}><div className={s.panelHeading}><div><h2>Import history</h2><p>A record of uploads and validation results.</p></div><span className={s.subtle}>{countLabel(imports.data?.length ?? 0, "upload")}</span></div>
        <div className={s.tableWrap}><table><thead><tr><th>File</th><th>Uploaded</th><th className={s.numeric}>Readings</th><th>Status</th></tr></thead><tbody>{imports.data?.map(r => <tr key={r.id}><td><span className={s.tableFile}><FileSpreadsheet size={16} /><span title={r.filename}>{r.filename}</span></span></td><td>{stamp(r.created_at)}</td><td className={s.numeric}>{r.count.toLocaleString()}</td><td><span className={r.result ? s.badgeSuccess : r.errors ? s.badgeWarning : s.badgeNeutral}>{r.result ? "Imported" : r.errors ? countLabel(r.errors, "issue") : "Preview only"}</span>{r.result && <small className={s.cellDetail}>{r.result.inserted} saved · {r.result.duplicates} duplicates</small>}</td></tr>)}{!imports.data?.length && <tr><td colSpan={4} className={s.emptyCell}>{imports.isPending ? "Loading import history…" : "No uploads yet. Your first import will appear here."}</td></tr>}</tbody></table></div>
      </section>
    </div>

    <div id="gateways-panel" role="tabpanel" aria-labelledby="gateways-tab" hidden={tab !== "gateways"}>
      <section className={s.panel}><div className={s.panelHeading}><div><h2>MillOS Edge agents</h2><p>Register a credential here, then install the separate read-only agent on an approved factory integration computer. The browser cannot connect directly to the DCS.</p></div>{admin && <button className={s.primary} onClick={() => { setAddingGateway(!addingGateway); setCredential(null); }}>{addingGateway ? <X size={14} /> : <Plus size={14} />}{addingGateway ? "Close setup" : "Register Edge agent"}</button>}</div>
        {!activeDevices.length && !addingGateway && <div className={s.gatewayEmpty}><div className={s.uploadIcon}><PlugZap size={25} strokeWidth={1.5} /></div><h3>Connect your first gateway</h3><p>Bring approved SCADA measurements into MillOS.<br />Start with a test connection before using plant data.</p><span><ShieldCheck size={13} /> Read-only access · No machine controls</span></div>}
        {addingGateway && admin && <form className={s.gatewayForm} onSubmit={e => { e.preventDefault(); const fields = new FormData(e.currentTarget); void action(async () => { setCredential(await api<Credential>("connections/gateways", { name: fields.get("name"), mode: fields.get("mode"), metric_keys: deviceKeys })); setAddingGateway(false); await cache.invalidateQueries({ queryKey: ["gateways"] }); }); }}>
          <div className={s.twoColumns}><label className={s.field}>Gateway name<input name="name" required maxLength={120} placeholder="e.g. Boiler house" /></label><label className={s.field}>Data destination<select name="mode"><option value="test">Test workspace</option><option value="recorded">Recorded plant data</option></select></label></div>
          <div className={s.metricHeading}><div><h3>Authorized measurements</h3><p>{deviceKeys.length} selected · this gateway can send only these readings</p></div><input type="search" aria-label="Find measurement" placeholder="Find a measurement…" value={metricSearch} onChange={e => setMetricSearch(e.target.value)} /></div>
          <div className={s.metricOptions}>{metrics.filter(m => `${m.label} ${m.key}`.toLowerCase().includes(metricSearch.toLowerCase())).map(m => <label key={m.key}><input type="checkbox" checked={deviceKeys.includes(m.key)} onChange={e => setDeviceKeys(e.target.checked ? [...deviceKeys, m.key] : deviceKeys.filter(k => k !== m.key))} /><span>{m.label}<small>{m.unit}</small></span></label>)}</div>
          <div className={s.actionBar}><span><ShieldCheck size={14} /> Scoped to this mill</span><button className={s.primary} disabled={busy || !deviceKeys.length}>Create gateway credential<ArrowRight size={14} /></button></div>
        </form>}
        {credential && <div className={s.credential}><div className={s.reviewHeading}><div><h3>Save this credential now</h3><p>It is shown once. Store it privately on the gateway computer.</p></div><span className={s.badgeSuccess}>Created</span></div><code>{credential.token}</code><p>Mill ID: <span className={s.mono}>{credential.tenant_id}</span> · {credential.mode}</p><div className={s.credentialActions}><button className={s.secondary} onClick={() => download("gateway-config.json", JSON.stringify({ api_url: "http://127.0.0.1:8000", tenant_id: credential.tenant_id, mode: credential.mode, endpoint: credential.mode === "test" ? "opc.tcp://127.0.0.1:4840/millos-test/" : "opc.tcp://REPLACE_WITH_APPROVED_SCADA:4840", approved_endpoints: credential.mode === "recorded" ? ["opc.tcp://REPLACE_WITH_APPROVED_SCADA:4840"] : [], interval_seconds: 5, outbox: "gateway-outbox.db", ...(credential.mode === "recorded" ? { security: { certificate: "client.der", private_key: "client-key.pem", server_certificate: "approved-server.der" } } : {}), tags: credential.metric_keys.map(key => ({ node_id: `ns=2;s=${key}`, metric_key: key, unit: metrics.find(m => m.key === key)?.unit })) }, null, 2), "application/json")}><ArrowDownToLine size={14} />Download configuration</button><button className={s.textButton} onClick={() => setCredential(null)}>Hide credential</button></div></div>}
        {!!devices.data?.length && <div className={s.tableWrap}><table><thead><tr><th>Gateway</th><th>Destination</th><th>Last delivery</th><th>Status</th><th /></tr></thead><tbody>{devices.data.map(d => <tr key={d.id}><td><span className={s.tableFile}><PlugZap size={16} />{d.name}</span><small className={s.cellDetail}>{countLabel(d.metric_keys.length, "measurement")}</small></td><td>{d.mode === "test" ? "Test workspace" : "Recorded data"}</td><td>{stamp(d.last_seen)}</td><td><span className={gatewayStatus(d) === "Receiving" ? s.badgeSuccess : gatewayStatus(d) === "Offline" ? s.badgeWarning : s.badgeNeutral}>{gatewayStatus(d)}</span></td><td>{admin && !d.revoked && <button className={s.textButton} disabled={busy} onClick={() => void action(async () => { await api(`connections/gateways/${d.id}/revoke`, {}); if (credential?.id === d.id) setCredential(null); await cache.invalidateQueries({ queryKey: ["gateways"] }); setMessage("Credential revoked. This gateway can no longer send data."); })}>Revoke</button>}</td></tr>)}</tbody></table></div>}
      </section>
      <details className={`${s.panel} ${s.setup}`}><summary><span><HelpCircle size={16} /> Gateway setup guide</span><ChevronDown size={15} /></summary><div><p>From <code>apps/gateway</code>, run <code>uv sync</code>. Save your configuration and set <code>MILLOS_GATEWAY_TOKEN</code> in the gateway’s environment.</p><pre>uv run millos-gateway --config gateway-config.json</pre><p>For a local test, first start <code>uv run millos-opcua-simulator</code> in another terminal. It provides cane_rate, steam_pressure and power_generated. Test readings appear below.</p><p>For a real mill, replace the sample node IDs with its approved tag mapping. Recorded connections require OPC UA SignAndEncrypt, trusted certificates and read-only server access. Remote MillOS APIs require HTTPS.</p></div></details>
      <section className={`${s.panel} ${s.testMonitor}`}><div className={s.panelHeading}><div><h2>Test monitor <span className={s.badgeNeutral}>Sandbox</span></h2><p>Test readings stay separate from your plant dashboard.</p></div><span className={s.subtle}><Clock3 size={13} /> Every 5 seconds</span></div><div className={s.tableWrap}><table><thead><tr><th>Measurement</th><th className={s.numeric}>Value</th><th>Unit</th><th>Quality</th></tr></thead><tbody>{Object.entries(test.data?.latest.values ?? {}).map(([key, value]) => <tr key={key}><td>{metrics.find(m => m.key === key)?.label ?? key}</td><td className={s.numeric}>{value ?? "—"}</td><td>{metrics.find(m => m.key === key)?.unit}</td><td><span className={test.data?.statuses[key]?.stale ? s.badgeWarning : s.badgeNeutral}>{test.data?.statuses[key]?.stale ? "Stale" : test.data?.statuses[key]?.quality}</span></td></tr>)}{!Object.keys(test.data?.latest.values ?? {}).length && <tr><td colSpan={4} className={s.emptyCell}>Waiting for the first test reading.</td></tr>}</tbody></table></div></section>
    </div>
  </div>;
}
