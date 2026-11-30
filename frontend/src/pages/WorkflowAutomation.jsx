import React, { useState, useEffect, useCallback, useRef } from "react";
import {
  SectionHeader,
  Button,
  Badge,
  EmptyState,
  Modal,
  Spinner,
} from "../components/common/index.jsx";
import api from "../services/api";
import { relativeTime } from "../utils/helpers";

const ACTION_LABELS = {
  set_priority: "Set Priority",
  assign_department: "Assign Department",
  create_task: "Create Task",
  update_task_status: "Update Task Status",
  notify: "Send Notification",
  generate_daily_report: "Generate Daily Report",
};

const TRIGGER_LABELS = {
  email_classified: "Email Classified",
  email_received: "Email Received",
  document_processed: "Document Processed",
  task_created: "Task Created",
  task_critical: "Critical Task Created",
  scheduled_daily: "Daily Schedule",
  manual: "Manual Trigger",
};

export default function WorkflowAutomation() {
  const detailRef = useRef(null);
  const [workflows, setWorkflows] = useState([]);
  const [logs, setLogs] = useState([]);
  const [selected, setSelected] = useState(null);
  const [loading, setLoading] = useState(true);
  const [executing, setExecuting] = useState(false);
  const [createOpen, setCreateOpen] = useState(false);
  const [logsOpen, setLogsOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [feedback, setFeedback] = useState("");
  const [error, setError] = useState("");

  const [newWf, setNewWf] = useState({
    name: "",
    description: "",
    trigger_event: "email_classified",
    cond_field: "category",
    cond_operator: "equals",
    cond_value: "Complaint",
    action_type: "create_task",
    action_param_title: "Follow up on escalated item",
    action_param_department: "Customer Support",
    action_param_priority: "High",
  });

  const fetchWorkflows = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [wfRes, logRes] = await Promise.all([
        api.get("/workflows", { params: { page_size: 100 } }),
        api.get("/workflows/logs", { params: { page_size: 30 } }),
      ]);
      const items = wfRes.data.items || [];
      setWorkflows(items);
      setLogs(logRes.data.items || []);
      setSelected((prev) => {
        if (!prev) return items[0] || null;
        return items.find((i) => i.id === prev.id) || items[0] || null;
      });
    } catch (err) {
      setError(err?.response?.data?.detail || "Failed to load workflows from MongoDB.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchWorkflows();
  }, [fetchWorkflows]);

  const showToast = (msg) => {
    setFeedback(msg);
    setTimeout(() => setFeedback(""), 4000);
  };

  const toggleActive = async (wf) => {
    setError("");
    try {
      const { data } = await api.patch(`/workflows/${wf.id}`, { is_active: !wf.is_active });
      setWorkflows((prev) => prev.map((w) => (w.id === data.id ? data : w)));
      if (selected?.id === data.id) setSelected(data);
      showToast(`Workflow "${data.name}" is now ${data.is_active ? "Active" : "Paused"}.`);
    } catch (err) {
      setError(err?.response?.data?.detail || "Failed to update workflow status.");
    }
  };

  const handleExecute = async () => {
    if (!selected) return;
    setExecuting(true);
    setError("");
    try {
      const { data } = await api.post(
        `/workflows/${selected.id}/execute?ignore_conditions=true`,
        { context: { source: "manual_dashboard_trigger" } }
      );
      await fetchWorkflows();
      showToast(`Executed "${selected.name}" — status: ${data.status} (${data.duration_ms} ms).`);
    } catch (err) {
      setError(err?.response?.data?.detail || "Workflow execution failed.");
    } finally {
      setExecuting(false);
    }
  };

  const handleDelete = async (wf) => {
    if (!window.confirm(`Delete workflow "${wf.name}"?`)) return;
    setError("");
    try {
      await api.delete(`/workflows/${wf.id}`);
      const remaining = workflows.filter((w) => w.id !== wf.id);
      setWorkflows(remaining);
      setSelected(remaining[0] || null);
      showToast(`Deleted workflow "${wf.name}".`);
    } catch (err) {
      setError(err?.response?.data?.detail || "Failed to delete workflow.");
    }
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    if (!newWf.name.trim()) return;
    setSaving(true);
    setError("");
    try {
      const conditions = newWf.cond_field.trim()
        ? [{ field: newWf.cond_field.trim(), operator: newWf.cond_operator, value: newWf.cond_value }]
        : [];

      let params = {};
      if (newWf.action_type === "create_task") {
        params = {
          title: newWf.action_param_title || "Automated Workflow Task",
          department: newWf.action_param_department || "Operations",
          priority: newWf.action_param_priority || "High",
        };
      } else if (newWf.action_type === "assign_department") {
        params = { department: newWf.action_param_department || "Customer Support" };
      } else if (newWf.action_type === "set_priority") {
        params = { priority: newWf.action_param_priority || "High" };
      } else if (newWf.action_type === "notify") {
        params = { message: newWf.action_param_title || `Workflow "${newWf.name}" triggered`, severity: "warning" };
      }

      const payload = {
        name: newWf.name.trim(),
        description: newWf.description.trim(),
        trigger_event: newWf.trigger_event,
        conditions,
        actions: [{ type: newWf.action_type, params }],
        is_active: true,
      };
      const { data } = await api.post("/workflows", payload);
      setWorkflows((prev) => [data, ...prev]);
      setSelected(data);
      setCreateOpen(false);
      setNewWf({ ...newWf, name: "", description: "" });
      showToast(`Created workflow "${data.name}" in MongoDB!`);
    } catch (err) {
      setError(err?.response?.data?.detail || "Failed to create workflow.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      {feedback && (
        <div className="bg-emerald-50 border border-emerald-200 rounded-xl px-4 py-3 text-sm text-emerald-800">
          ✅ {feedback}
        </div>
      )}
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-xl px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: "Total Workflows", value: workflows.length, color: "bg-indigo-50 text-indigo-700" },
          { label: "Active", value: workflows.filter((w) => w.is_active).length, color: "bg-emerald-50 text-emerald-700" },
          {
            label: "Total Runs",
            value: workflows.reduce((s, w) => s + (w.execution_count || 0), 0),
            color: "bg-blue-50 text-blue-700",
          },
          { label: "Paused", value: workflows.filter((w) => !w.is_active).length, color: "bg-slate-100 text-slate-600" },
        ].map((s) => (
          <div key={s.label} className={`rounded-xl p-4 border border-slate-200 ${s.color}`}>
            <p className="text-xs font-medium opacity-80">{s.label}</p>
            <p className="text-2xl font-bold mt-1">{s.value}</p>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Workflow list */}
        <div className="lg:col-span-1 bg-white border border-slate-200 rounded-xl shadow-sm">
          <div className="p-4 border-b border-slate-100">
            <SectionHeader
              title="Workflows"
              action={
                <Button size="sm" onClick={() => setCreateOpen(true)}>
                  + Create
                </Button>
              }
            />
          </div>
          <div className="divide-y divide-slate-100 max-h-[320px] lg:max-h-[540px] overflow-y-auto">
            {loading ? (
              <div className="flex justify-center py-12">
                <Spinner />
              </div>
            ) : workflows.length === 0 ? (
              <EmptyState icon="⚙️" title="No workflows yet" description="Create an automation rule to react to emails, PDFs, or tasks." />
            ) : (
              workflows.map((wf) => (
                <button
                  key={wf.id}
                  type="button"
                  onClick={() => {
                    setSelected(wf);
                    if (window.innerWidth < 1024) {
                      setTimeout(() => detailRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 50);
                    }
                  }}
                  className={`w-full text-left px-4 py-3 hover:bg-slate-50 transition-colors ${
                    selected?.id === wf.id ? "bg-indigo-50 border-l-2 border-indigo-500" : ""
                  }`}
                >
                  <div className="flex items-center justify-between mb-1">
                    <p className="text-sm font-medium text-slate-800 truncate">{wf.name}</p>
                    <span className={`h-2 w-2 rounded-full flex-shrink-0 ${wf.is_active ? "bg-emerald-500" : "bg-slate-300"}`} />
                  </div>
                  <p className="text-xs text-slate-500">{TRIGGER_LABELS[wf.trigger_event] || wf.trigger_event}</p>
                  <p className="text-[10px] text-slate-400 mt-1">{wf.execution_count} runs</p>
                </button>
              ))
            )}
          </div>
        </div>

        {/* Workflow detail */}
        <div ref={detailRef} className="lg:col-span-2 bg-white border border-slate-200 rounded-xl shadow-sm min-w-0">
          {!selected ? (
            <div className="flex items-center justify-center h-64">
              <EmptyState icon="⚙️" title="Select a workflow" description="Click a workflow to view its rules and execute it." />
            </div>
          ) : (
            <div className="p-4 sm:p-6 space-y-5">
              <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
                <div className="min-w-0">
                  <h3 className="text-base font-semibold text-slate-900 break-words">{selected.name}</h3>
                  {selected.description && <p className="text-xs text-slate-500 mt-0.5">{selected.description}</p>}
                  <p className="text-xs text-slate-400 mt-1">
                    {selected.execution_count} total executions
                    {selected.last_executed_at ? ` · Last run ${relativeTime(selected.last_executed_at)}` : ""}
                  </p>
                </div>
                <div className="flex items-center gap-2 flex-shrink-0">
                  <span
                    className={`text-xs font-medium px-2.5 py-1 rounded-full ${
                      selected.is_active ? "bg-emerald-100 text-emerald-700" : "bg-slate-100 text-slate-500"
                    }`}
                  >
                    {selected.is_active ? "Active" : "Paused"}
                  </span>
                  <Button size="sm" variant="secondary" onClick={() => toggleActive(selected)}>
                    {selected.is_active ? "⏸ Pause" : "▶ Resume"}
                  </Button>
                </div>
              </div>

              <div className="bg-slate-50 rounded-xl p-4 space-y-4">
                <div>
                  <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2">⚡ TRIGGER</p>
                  <div className="bg-blue-50 border border-blue-100 rounded-lg px-3 py-2 text-sm font-medium text-blue-800">
                    When: {TRIGGER_LABELS[selected.trigger_event] || selected.trigger_event}
                  </div>
                </div>

                {selected.conditions?.length > 0 && (
                  <div>
                    <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2">🔍 CONDITIONS</p>
                    <div className="space-y-1.5">
                      {selected.conditions.map((c, i) => (
                        <div key={i} className="bg-amber-50 border border-amber-100 rounded-lg px-3 py-2 text-sm text-amber-800">
                          <code>{c.field}</code> <strong>{c.operator}</strong> <code>{String(c.value)}</code>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                <div>
                  <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2">▶ ACTIONS</p>
                  <div className="space-y-1.5">
                    {selected.actions.map((a, i) => (
                      <div key={i} className="bg-emerald-50 border border-emerald-100 rounded-lg px-3 py-2 text-sm text-emerald-800">
                        {i + 1}. {ACTION_LABELS[a.type] || a.type}
                        {a.params && Object.keys(a.params).length > 0 && (
                          <span className="text-xs text-emerald-700 ml-2">
                            ({Object.entries(a.params).map(([k, v]) => `${k}: ${v}`).join(", ")})
                          </span>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              <div className="flex flex-wrap gap-2 pt-2 border-t border-slate-100">
                <Button size="sm" onClick={handleExecute} disabled={executing}>
                  {executing ? "Executing…" : "▶ Execute Now"}
                </Button>
                <Button size="sm" variant="secondary" onClick={() => setLogsOpen(!logsOpen)}>
                  📋 {logsOpen ? "Hide Execution Logs" : `Execution Logs (${logs.length})`}
                </Button>
                <Button size="sm" variant="danger" onClick={() => handleDelete(selected)}>
                  🗑 Delete
                </Button>
              </div>

              {logsOpen && (
                <div className="border-t border-slate-100 pt-4 space-y-2">
                  <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide">
                    Recent Execution History
                  </p>
                  {logs.length === 0 ? (
                    <p className="text-xs text-slate-400">No workflow executions recorded yet.</p>
                  ) : (
                    <div className="divide-y divide-slate-100 max-h-56 overflow-y-auto border border-slate-100 rounded-lg">
                      {logs.map((log) => (
                        <div key={log.id} className="px-3 py-2.5 text-xs flex items-center justify-between gap-2">
                          <div>
                            <p className="font-medium text-slate-800">{log.workflow_name}</p>
                            <p className="text-slate-500">
                              {log.actions_executed?.join(", ") || log.error_message || "No actions executed"}
                            </p>
                          </div>
                          <div className="text-right flex-shrink-0">
                            <Badge
                              className={
                                log.status === "success"
                                  ? "bg-emerald-50 text-emerald-700 border-emerald-200"
                                  : "bg-red-50 text-red-700 border-red-200"
                              }
                            >
                              {log.status}
                            </Badge>
                            <p className="text-[10px] text-slate-400 mt-0.5">
                              {log.duration_ms}ms · {relativeTime(log.executed_at)}
                            </p>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Create Workflow Modal */}
      <Modal open={createOpen} onClose={() => setCreateOpen(false)} title="Create Automation Workflow">
        <form onSubmit={handleCreate} className="space-y-3">
          <input
            required
            className="w-full border border-slate-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
            placeholder="Workflow name (e.g. Escalate Urgent Complaints)"
            value={newWf.name}
            onChange={(e) => setNewWf({ ...newWf, name: e.target.value })}
          />
          <input
            className="w-full border border-slate-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
            placeholder="Description (optional)"
            value={newWf.description}
            onChange={(e) => setNewWf({ ...newWf, description: e.target.value })}
          />
          <div>
            <label className="text-xs font-medium text-slate-600 block mb-1">WHEN (Trigger Event)</label>
            <select
              value={newWf.trigger_event}
              onChange={(e) => setNewWf({ ...newWf, trigger_event: e.target.value })}
              className="w-full border border-slate-200 rounded-lg px-3 py-2 text-sm bg-white"
            >
              {Object.entries(TRIGGER_LABELS).map(([val, lbl]) => (
                <option key={val} value={val}>
                  {lbl}
                </option>
              ))}
            </select>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
            <input
              className="border border-slate-200 rounded-lg px-2.5 py-2 text-xs"
              placeholder="Field (e.g. category)"
              value={newWf.cond_field}
              onChange={(e) => setNewWf({ ...newWf, cond_field: e.target.value })}
            />
            <select
              value={newWf.cond_operator}
              onChange={(e) => setNewWf({ ...newWf, cond_operator: e.target.value })}
              className="border border-slate-200 rounded-lg px-2 py-2 text-xs bg-white"
            >
              <option value="equals">equals</option>
              <option value="not_equals">not_equals</option>
              <option value="contains">contains</option>
            </select>
            <input
              className="border border-slate-200 rounded-lg px-2.5 py-2 text-xs"
              placeholder="Value (e.g. Complaint)"
              value={newWf.cond_value}
              onChange={(e) => setNewWf({ ...newWf, cond_value: e.target.value })}
            />
          </div>
          <div>
            <label className="text-xs font-medium text-slate-600 block mb-1">THEN (Action)</label>
            <select
              value={newWf.action_type}
              onChange={(e) => setNewWf({ ...newWf, action_type: e.target.value })}
              className="w-full border border-slate-200 rounded-lg px-3 py-2 text-sm bg-white"
            >
              {Object.entries(ACTION_LABELS).map(([val, lbl]) => (
                <option key={val} value={val}>
                  {lbl}
                </option>
              ))}
            </select>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            <input
              className="border border-slate-200 rounded-lg px-2.5 py-2 text-xs"
              placeholder="Task title / Notification text"
              value={newWf.action_param_title}
              onChange={(e) => setNewWf({ ...newWf, action_param_title: e.target.value })}
            />
            <input
              className="border border-slate-200 rounded-lg px-2.5 py-2 text-xs"
              placeholder="Department"
              value={newWf.action_param_department}
              onChange={(e) => setNewWf({ ...newWf, action_param_department: e.target.value })}
            />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="secondary" onClick={() => setCreateOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={saving}>
              {saving ? "Saving…" : "Save Workflow"}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
