"use client";

import { useState } from "react";
import { Fragment, forwardRef, type FormEvent, type InputHTMLAttributes, type ReactNode, type SelectHTMLAttributes } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { ArrowRight, Check, Plus, RefreshCw } from "lucide-react";
import { useMillRole } from "@/components/app-shell";

type ModuleKind = "equipment" | "production" | "breakdowns" | "handovers";
type RecordItem = Record<string, unknown>;
type Department = { id: string; name: string };
type Equipment = { id: string; tag: string; name: string; category: string; status: string; department_id: string | null };

const config: Record<ModuleKind, { title: string; intro: string; endpoint: string; empty: string }> = {
  equipment: { title: "Equipment", intro: "Maintain the mill's operational equipment register.", endpoint: "equipment", empty: "No equipment has been registered for this mill." },
  production: { title: "Production records", intro: "Enter a shift-attributed measurement with its unit and event time.", endpoint: "production-records", empty: "No production records have been entered." },
  breakdowns: { title: "Breakdowns", intro: "Report equipment issues and track ownership through resolution.", endpoint: "breakdowns", empty: "No breakdowns have been reported." },
  handovers: { title: "Shift handovers", intro: "Capture shift context, pending work and acknowledgement.", endpoint: "shift-reports", empty: "No handovers have been submitted." },
};

async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api/millos/${path}`, { ...init, headers: { "content-type": "application/json", ...init?.headers } });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.detail ?? body.error ?? "The request could not be completed.");
  return body as T;
}

function millTime(value: string) {
  return `${value}:00+05:30`;
}

export function OperationsModule({ kind, recordId }: { kind: ModuleKind; recordId?: string }) {
  const queryClient = useQueryClient();
  const role = useMillRole();
  const [message, setMessage] = useState("");
  const endpoint = config[kind].endpoint;
  const recordsQuery = useQuery<RecordItem[]>({
    queryKey: recordId ? [endpoint, recordId] : [endpoint],
    queryFn: () => api(endpoint + (recordId ? "?record_id=" + encodeURIComponent(recordId) : "")),
  });
  const departmentsQuery = useQuery<Department[]>({ queryKey: ["departments"], queryFn: () => api("departments"), enabled: kind === "equipment" || kind === "production" });
  const equipmentQuery = useQuery<Equipment[]>({ queryKey: ["equipment"], queryFn: () => api("equipment"), enabled: kind === "breakdowns" });
  const breakdownsQuery = useQuery<RecordItem[]>({ queryKey: ["breakdowns"], queryFn: () => api("breakdowns"), enabled: kind === "handovers" });
  const mutation = useMutation({
    mutationFn: ({ path, body, method = "POST" }: { path: string; body?: unknown; method?: string }) =>
      api(path, { method, body: body === undefined ? undefined : JSON.stringify(body) }),
    onSuccess: async () => {
      setMessage("Saved. The record is now visible in this mill workspace.");
      await queryClient.invalidateQueries({ queryKey: [config[kind].endpoint] });
      await queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      await queryClient.invalidateQueries({ queryKey: ["daily-view"] });
      if (kind === "handovers") await queryClient.invalidateQueries({ queryKey: ["daily-shifts"] });
    },
    onError: (error: Error) => setMessage(error.message),
  });
  const submit = (path: string, body: unknown) => { setMessage(""); mutation.mutate({ path, body }); };
  const title = config[kind];
  const records = recordsQuery.data ?? [];
  const departments = departmentsQuery.data ?? [];
  const equipment = equipmentQuery.data ?? [];

  return <main className="module-page">
    <div className="page-title-row"><div><div className="eyebrow">MILL OPERATIONS</div><h1 className="page-title">{title.title}</h1><p className="page-subtitle">{title.intro}</p></div><div className="page-actions"><span className="evaluation-badge"><span /> Manual entry · Evaluation environment</span></div></div>
    <div className="module-grid">
      <section className="content-panel module-form-panel"><div className="panel-heading"><div><h2>{kind === "equipment" ? "Register equipment" : kind === "production" ? "New production record" : kind === "breakdowns" ? "Report a breakdown" : "Create shift handover"}</h2><p>Fields are validated by the API before saving.</p></div></div>
        {kind === "equipment" && <><DepartmentForm departments={departments} onSubmit={(name) => submit("departments", { name })} saving={mutation.isPending} /><EquipmentForm departments={departments} onSubmit={(body) => submit("equipment", body)} saving={mutation.isPending} /></>}
        {kind === "production" && <ProductionForm departments={departments} onSubmit={(body) => submit("production-records", body)} saving={mutation.isPending} />}
        {kind === "breakdowns" && <BreakdownForm equipment={equipment.filter((item) => item.status !== "archived")} onSubmit={(body) => submit("breakdowns", body)} saving={mutation.isPending} />}
        {kind === "handovers" && <HandoverForm breakdowns={breakdownsQuery.data ?? []} onSubmit={(body) => submit("shift-reports", body)} saving={mutation.isPending} />}
        {message && <div className={`form-feedback ${mutation.isError ? "is-error" : "is-success"}`} role="status">{mutation.isError ? <RefreshCw size={14} /> : <Check size={14} />}{message}</div>}
      </section>
      <section className="content-panel module-list-panel"><div className="panel-heading"><div><h2>Recent records</h2><p>{records.length} {records.length === 1 ? "record" : "records"} in this mill</p></div><span className="record-source">SOURCE ATTRIBUTED</span></div>
        {recordsQuery.isLoading && <p className="table-state">Loading records…</p>}
        {recordsQuery.isError && <p className="table-state error-text">{(recordsQuery.error as Error).message}</p>}
        {!recordsQuery.isLoading && !recordsQuery.isError && records.length === 0 && <div className="table-state empty-state">{title.empty}</div>}
        {!recordsQuery.isLoading && !recordsQuery.isError && records.length > 0 && <RecordTable kind={kind} records={records} equipment={equipment} role={role} onAcknowledge={(id) => mutation.mutate({ path: `shift-reports/${id}/acknowledge` })} onApprove={(id) => mutation.mutate({ path: `production-records/${id}/approve` })} onCorrect={(id, body) => mutation.mutateAsync({ path: `production-records/${id}`, body, method: "PATCH" })} onArchive={(id, reason) => mutation.mutateAsync({ path: `equipment/${id}/archive`, body: { reason } })} onVoid={(id, reason) => mutation.mutateAsync({ path: `production-records/${id}/void`, body: { reason } })} acknowledging={mutation.isPending} />}
        {kind === "breakdowns" && equipment.length === 0 && equipmentQuery.isFetched && <p className="table-hint">Register equipment first so breakdowns can reference a mill asset.</p>}
      </section>
    </div>
  </main>;
}

function DepartmentForm({ departments, onSubmit, saving }: { departments: Department[]; onSubmit: (name: string) => void; saving: boolean }) {
  const schema = z.object({ name: z.string().trim().min(2, "Enter at least two characters.").max(120) });
  const form = useForm<z.infer<typeof schema>>({ resolver: zodResolver(schema), defaultValues: { name: "" } });
  return <form className="department-create" onSubmit={form.handleSubmit((values) => onSubmit(values.name))}>
    <div className="department-list"><b>Departments</b><span>{departments.length ? departments.map((item) => item.name).join(" · ") : "None configured"}</span></div>
    <div className="department-add"><input aria-label="New department name" placeholder="Add department" {...form.register("name")} /><button type="submit" aria-label="Create department" disabled={saving}><Plus size={15} /></button></div>
    {form.formState.errors.name && <span className="field-error">{form.formState.errors.name.message}</span>}
  </form>;
}

function EquipmentForm({ departments, onSubmit, saving }: { departments: Department[]; onSubmit: (body: unknown) => void; saving: boolean }) {
  const schema = z.object({ tag: z.string().trim().min(1, "Enter an equipment tag.").max(80), name: z.string().trim().min(1).max(160), category: z.string().trim().min(1).max(80), department_id: z.string() });
  const form = useForm<z.infer<typeof schema>>({ resolver: zodResolver(schema), defaultValues: { tag: "", name: "", category: "", department_id: "" } });
  return <form className="operation-form" onSubmit={form.handleSubmit((values) => onSubmit({ ...values, department_id: values.department_id || null }))}>
    <div className="form-grid"><TextField label="Equipment tag" placeholder="e.g. P-014" error={form.formState.errors.tag?.message} {...form.register("tag")} /><TextField label="Equipment name" placeholder="Pump 14" error={form.formState.errors.name?.message} {...form.register("name")} /><TextField label="Category" placeholder="Pump, conveyor…" error={form.formState.errors.category?.message} {...form.register("category")} /><SelectField label="Department" {...form.register("department_id")}><option value="">No department assigned</option>{departments.map((dept) => <option value={dept.id} key={dept.id}>{dept.name}</option>)}</SelectField></div>
    <button className="button button-green form-submit" type="submit" disabled={saving}>{saving ? "Saving…" : "Register equipment"}<ArrowRight size={15} /></button>
  </form>;
}

function ProductionForm({ departments, onSubmit, saving }: { departments: Department[]; onSubmit: (body: unknown) => void; saving: boolean }) {
  const schema = z.object({ metric_key: z.string().trim().min(1).max(100), value: z.string().regex(/^-?\d+(\.\d+)?$/, "Enter a decimal number."), unit: z.string().trim().min(1).max(40), shift_label: z.string().trim().min(1).max(100), event_at: z.string().regex(/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/, "Enter both the date and time."), department_id: z.string(), notes: z.string().max(2000) });
  const form = useForm<z.infer<typeof schema>>({ resolver: zodResolver(schema), defaultValues: { metric_key: "", value: "", unit: "", shift_label: "", event_at: "", department_id: "", notes: "" } });
  return <form className="operation-form" noValidate onSubmit={form.handleSubmit((values) => onSubmit({ metric_key: values.metric_key, value: values.value, unit: values.unit, shift_label: values.shift_label, event_at: millTime(values.event_at), department_id: values.department_id || null, notes: values.notes || null }))}>
    <div className="form-grid"><TextField label="Metric name" placeholder="Use the mill's approved label" error={form.formState.errors.metric_key?.message} {...form.register("metric_key")} /><TextField label="Value" inputMode="decimal" placeholder="Enter value" error={form.formState.errors.value?.message} {...form.register("value")} /><TextField label="Unit" placeholder="e.g. tonne" error={form.formState.errors.unit?.message} {...form.register("unit")} /><TextField label="Shift label" placeholder="e.g. A / Day shift" error={form.formState.errors.shift_label?.message} {...form.register("shift_label")} /><SelectField label="Department" {...form.register("department_id")}><option value="">No department selected</option>{departments.map((dept) => <option value={dept.id} key={dept.id}>{dept.name}</option>)}</SelectField><TextField label="Event time · Mill local time (IST)" type="datetime-local" error={form.formState.errors.event_at?.message} {...form.register("event_at")} /><TextField label="Notes (optional)" placeholder="Context for this entry" {...form.register("notes")} /></div>
    <p className="form-note">Department is optional. Add one from Equipment if your mill uses departments. Enter the full event date and time. Manual timestamps use the Asia/Kolkata offset. Mill-approved definitions are needed before using reports as official figures.</p>
    <button className="button button-green form-submit" type="submit" disabled={saving}>{saving ? "Saving…" : "Save production record"}<ArrowRight size={15} /></button>
  </form>;
}

function BreakdownForm({ equipment, onSubmit, saving }: { equipment: Equipment[]; onSubmit: (body: unknown) => void; saving: boolean }) {
  const schema = z.object({ equipment_id: z.string().uuid("Select a registered asset."), category: z.string().trim().min(1).max(80), started_at: z.string(), notes: z.string().max(4000) });
  const form = useForm<z.infer<typeof schema>>({ resolver: zodResolver(schema), defaultValues: { equipment_id: "", category: "", started_at: "", notes: "" } });
  return <form className="operation-form" onSubmit={form.handleSubmit((values) => onSubmit({ equipment_id: values.equipment_id, category: values.category, started_at: values.started_at ? millTime(values.started_at) : null, notes: values.notes }))}>
    <div className="form-grid"><SelectField label="Equipment" error={form.formState.errors.equipment_id?.message} {...form.register("equipment_id")}><option value="">Select equipment</option>{equipment.map((item) => <option value={item.id} key={item.id}>{item.tag} · {item.name}</option>)}</SelectField><TextField label="Breakdown category" placeholder="Use mill terminology" error={form.formState.errors.category?.message} {...form.register("category")} /><TextField label="Start time · IST (optional)" type="datetime-local" {...form.register("started_at")} /><TextField label="Report notes" placeholder="Observed issue or symptom" error={form.formState.errors.notes?.message} {...form.register("notes")} /></div>
    <p className="form-note">Reporting a breakdown does not calculate official downtime. Start and end semantics need mill approval.</p>
    <button className="button button-green form-submit" type="submit" disabled={saving || equipment.length === 0}>{saving ? "Saving…" : "Report breakdown"}<ArrowRight size={15} /></button>
  </form>;
}

function HandoverForm({ breakdowns, onSubmit, saving }: { breakdowns: RecordItem[]; onSubmit: (body: unknown) => void; saving: boolean }) {
  const schema = z.object({ shift_name: z.string().trim().min(1).max(100), shift_started_at: z.string().min(1), shift_ended_at: z.string().min(1), summary: z.string().trim().min(1).max(8000), pending_actions: z.string().max(8000), related_breakdown_id: z.string() });
  const form = useForm<z.infer<typeof schema>>({ resolver: zodResolver(schema), defaultValues: { shift_name: "", shift_started_at: "", shift_ended_at: "", summary: "", pending_actions: "", related_breakdown_id: "" } });
  return <form className="operation-form" onSubmit={form.handleSubmit((values) => onSubmit({ shift_name: values.shift_name, shift_started_at: millTime(values.shift_started_at), shift_ended_at: millTime(values.shift_ended_at), summary: values.summary, pending_actions: values.pending_actions, related_breakdown_id: values.related_breakdown_id || null }))}>
    <div className="form-grid"><TextField label="Shift name" placeholder="e.g. A shift" error={form.formState.errors.shift_name?.message} {...form.register("shift_name")} /><TextField label="Shift started · IST" type="datetime-local" error={form.formState.errors.shift_started_at?.message} {...form.register("shift_started_at")} /><TextField label="Shift ended · IST" type="datetime-local" error={form.formState.errors.shift_ended_at?.message} {...form.register("shift_ended_at")} /><TextField label="Shift summary" placeholder="Key events and context" error={form.formState.errors.summary?.message} {...form.register("summary")} /><TextField label="Pending actions" placeholder="Owner and next step, if known" {...form.register("pending_actions")} /></div>
    <SelectField label="Related breakdown (optional)" {...form.register("related_breakdown_id")}><option value="">No linked breakdown</option>{breakdowns.map((item) => <option key={String(item.id)} value={String(item.id)}>{String(item.category)} · {String(item.status)}</option>)}</SelectField>
    <p className="form-note">Enter both dates for shifts that cross midnight. The end time must follow the start time. Select a breakdown only when the pending action specifically concerns it.</p>
    <button className="button button-green form-submit" type="submit" disabled={saving}>{saving ? "Saving…" : "Submit handover"}<ArrowRight size={15} /></button>
  </form>;
}

type CommonFieldProps = InputHTMLAttributes<HTMLInputElement> & { label: string; error?: string };
const TextField = forwardRef<HTMLInputElement, CommonFieldProps>(function TextField({ label, error, id, ...props }, ref) {
  const fieldId = id ?? props.name;
  return <div className="field-wrap"><label htmlFor={fieldId}>{label}</label><input id={fieldId} ref={ref} aria-invalid={Boolean(error)} aria-describedby={error ? `${fieldId}-error` : undefined} {...props} />{error && <span className="field-error" id={`${fieldId}-error`}>{error}</span>}</div>;
});

type SelectProps = SelectHTMLAttributes<HTMLSelectElement> & { label: string; error?: string; children: ReactNode };
const SelectField = forwardRef<HTMLSelectElement, SelectProps>(function SelectField({ label, error, id, children, ...props }, ref) {
  const fieldId = id ?? props.name;
  return <div className="field-wrap"><label htmlFor={fieldId}>{label}</label><select id={fieldId} ref={ref} aria-invalid={Boolean(error)} aria-describedby={error ? `${fieldId}-error` : undefined} {...props}>{children}</select>{error && <span className="field-error" id={`${fieldId}-error`}>{error}</span>}</div>;
});

function RecordTable({ kind, records, equipment, role, onAcknowledge, onApprove, onCorrect, onArchive, onVoid, acknowledging }: {
  kind: ModuleKind;
  records: RecordItem[];
  equipment: Equipment[];
  role?: string;
  onAcknowledge: (id: string) => void;
  onApprove: (id: string) => void;
  onCorrect: (id: string, body: unknown) => Promise<unknown>;
  onArchive: (id: string, reason: string) => Promise<unknown>;
  onVoid: (id: string, reason: string) => Promise<unknown>;
  acknowledging: boolean;
}) {
  const [correctingId, setCorrectingId] = useState<string | null>(null);
  const [dispositionId, setDispositionId] = useState<string | null>(null);
  const equipmentById = new Map(equipment.map((item) => [item.id, item.tag]));
  const date = (value: unknown) => typeof value === "string" ? new Intl.DateTimeFormat("en-IN", { dateStyle: "medium", timeStyle: "short", timeZone: "Asia/Kolkata" }).format(new Date(value)) : "—";
  const canReviewProduction = ["mill_owner", "factory_manager", "department_manager"].includes(role ?? "");
  const canManageEquipment = ["mill_owner", "factory_manager", "department_manager", "chief_engineer", "engineer"].includes(role ?? "");
  return <div className="records-table-wrap"><table className="records-table"><thead><tr>{kind === "equipment" ? <><th>Asset</th><th>Category</th><th>Department</th><th>Status</th><th>Action</th></> : kind === "production" ? <><th>Metric</th><th>Value</th><th>Source</th><th>Event time</th><th>Review</th></> : kind === "breakdowns" ? <><th>Equipment</th><th>Category</th><th>Status</th><th>Reported</th></> : <><th>Shift</th><th>Summary</th><th>Submitted</th><th>Acknowledgement</th><th /></>}</tr></thead><tbody>{records.map((record) => <Fragment key={String(record.id)}><tr id={`record-${String(record.id)}`}>
    {kind === "equipment" && <><td><b>{String(record.tag)}</b><small>{String(record.name)}</small></td><td>{String(record.category)}</td><td>{String(record.department_id ?? "Unassigned")}</td><td><span className="status-pill">{String(record.status)}</span>{record.status === "archived" && <small>{String(record.archive_reason ?? "Reason unavailable")}</small>}</td><td>{canManageEquipment && record.status !== "archived" && <button className="table-action" disabled={acknowledging} onClick={() => setDispositionId(String(record.id))}>Archive</button>}</td></>}
    {kind === "production" && <><td><b>{String(record.metric_key)}</b><small>{String(record.approval_status)} · Shift {String(record.shift_label ?? "unassigned")}</small></td><td>{String(record.value)} {String(record.unit)}</td><td><span className="source-pill">{String(record.source)}</span></td><td>{date(record.event_at)}</td><td className="production-review-cell">
      <small>Entered by {String(record.entered_by_name ?? "Unknown")}</small>
      {record.approval_status === "approved" ? <small>Approved by {String(record.approved_by_name ?? "Unknown")}</small> : record.approval_status === "voided" ? <small>Voided: {String(record.void_reason ?? "Reason unavailable")}</small> : <small>Awaiting approval</small>}
      {canReviewProduction && record.approval_status !== "voided" && <div className="table-actions">
        {record.approval_status === "submitted" && <button className="table-action" disabled={acknowledging} onClick={() => onApprove(String(record.id))}>Approve</button>}
        <button className="table-action" disabled={acknowledging} onClick={() => setCorrectingId(correctingId === String(record.id) ? null : String(record.id))}>{correctingId === String(record.id) ? "Cancel" : "Correct"}</button>
        <button className="table-action" disabled={acknowledging} onClick={() => setDispositionId(String(record.id))}>Void</button>
      </div>}
    </td></>}
    {kind === "breakdowns" && <><td><b>{equipmentById.get(String(record.equipment_id)) ?? "Mill equipment"}</b></td><td>{String(record.category)}</td><td><span className={`status-pill ${record.status === "resolved" ? "status-done" : "status-open"}`}>{String(record.status)}</span></td><td>{date(record.reported_at)}</td></>}
    {kind === "handovers" && <><td><b>{String(record.shift_name)}</b><small>{date(record.shift_started_at)} – {date(record.shift_ended_at)}</small></td><td className="summary-cell">{String(record.summary)}</td><td>{date(record.submitted_at)}</td><td>{record.acknowledged_at ? <span className="status-pill status-done">Acknowledged</span> : <span className="status-pill status-open">Pending</span>}</td><td>{!record.acknowledged_at && <button className="table-action" disabled={acknowledging} onClick={() => onAcknowledge(String(record.id))}>Acknowledge</button>}</td></>}
  </tr>{kind === "production" && correctingId === String(record.id) && <tr><td colSpan={5}><ProductionCorrectionForm record={record} saving={acknowledging} onSubmit={(body) => onCorrect(String(record.id), body)} onCancel={() => setCorrectingId(null)} /></td></tr>}{(kind === "equipment" || kind === "production") && dispositionId === String(record.id) && <tr><td colSpan={5}><DispositionForm action={kind === "equipment" ? "Archive" : "Void"} saving={acknowledging} onSubmit={(reason) => kind === "equipment" ? onArchive(String(record.id), reason) : onVoid(String(record.id), reason)} onCancel={() => setDispositionId(null)} /></td></tr>}</Fragment>)}</tbody></table></div>;
}

function DispositionForm({ action, saving, onSubmit, onCancel }: {
  action: "Archive" | "Void";
  saving: boolean;
  onSubmit: (reason: string) => Promise<unknown>;
  onCancel: () => void;
}) {
  const [reason, setReason] = useState("");
  const [error, setError] = useState("");
  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const trimmed = reason.trim();
    if (trimmed.length < 8) { setError("Enter a reason of at least 8 characters."); return; }
    try { await onSubmit(trimmed); onCancel(); } catch (cause) {
      setError(cause instanceof Error ? cause.message : "The action could not be completed.");
    }
  };
  return <form className="operation-form production-correction-form" onSubmit={submit}>
    <h3>{action} this {action === "Archive" ? "equipment" : "production record"}?</h3>
    <p className="form-note">The record remains in history. This action requires a reason and is audited.</p>
    <TextField id="disposition-reason" label={`${action} reason`} value={reason} onChange={(event) => setReason(event.target.value)} error={error} />
    <div className="table-actions"><button className="button button-green" type="submit" disabled={saving}>Confirm {action.toLowerCase()}</button><button className="table-action" type="button" onClick={onCancel}>Cancel</button></div>
  </form>;
}

function ProductionCorrectionForm({ record, saving, onSubmit, onCancel }: {
  record: RecordItem;
  saving: boolean;
  onSubmit: (body: unknown) => Promise<unknown>;
  onCancel: () => void;
}) {
  const schema = z.object({
    metric_key: z.string().trim().min(1).max(100),
    value: z.string().regex(/^-?\d+(\.\d+)?$/, "Enter a decimal number."),
    unit: z.string().trim().min(1).max(40),
    shift_label: z.string().trim().min(1).max(100),
    notes: z.string().max(2000),
    reason: z.string().trim().min(8, "Explain the correction in at least 8 characters.").max(1000),
  });
  const form = useForm<z.infer<typeof schema>>({
    resolver: zodResolver(schema),
    defaultValues: {
      metric_key: String(record.metric_key ?? ""),
      value: String(record.value ?? ""),
      unit: String(record.unit ?? ""),
      shift_label: String(record.shift_label ?? ""),
      notes: String(record.notes ?? ""),
      reason: "",
    },
  });
  const submit = async (values: z.infer<typeof schema>) => {
    try {
      await onSubmit({ ...values, notes: values.notes || null });
      onCancel();
    } catch (error) {
      form.setError("root", { message: error instanceof Error ? error.message : "The correction could not be saved." });
    }
  };
  return <form className="operation-form production-correction-form" onSubmit={form.handleSubmit(submit)}>
    <h3>Correct production record</h3>
    <div className="form-grid">
      <TextField label="Metric name" {...form.register("metric_key")} error={form.formState.errors.metric_key?.message} />
      <TextField label="Value" inputMode="decimal" {...form.register("value")} error={form.formState.errors.value?.message} />
      <TextField label="Unit" {...form.register("unit")} error={form.formState.errors.unit?.message} />
      <TextField label="Shift label" {...form.register("shift_label")} error={form.formState.errors.shift_label?.message} />
      <TextField label="Notes" {...form.register("notes")} error={form.formState.errors.notes?.message} />
      <TextField label="Correction reason" {...form.register("reason")} error={form.formState.errors.reason?.message} />
    </div>
    {form.formState.errors.root?.message && <p className="field-error" role="alert">{form.formState.errors.root.message}</p>}
    <div className="table-actions">
      <button className="button button-green" type="submit" disabled={saving}>{saving ? "Saving…" : "Save correction"}</button>
      <button className="table-action" type="button" onClick={onCancel}>Cancel</button>
    </div>
  </form>;
}
