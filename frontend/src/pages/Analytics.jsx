import React, { useState, useEffect, useCallback } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import { SectionHeader, Button, Spinner, EmptyState } from "../components/common/index.jsx";
import api from "../services/api";

const CATEGORY_COLORS = ["#6366F1", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6", "#3B82F6"];
const TASK_COLORS = {
  Pending: "#94A3B8",
  "In Progress": "#3B82F6",
  Completed: "#10B981",
  Failed: "#EF4444",
};

export default function Analytics() {
  const [days, setDays] = useState(7);
  const [overview, setOverview] = useState(null);
  const [activity, setActivity] = useState(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [report, setReport] = useState(null);
  const [error, setError] = useState("");

  const loadAnalytics = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [ovRes, actRes] = await Promise.all([
        api.get("/analytics/overview"),
        api.get("/analytics/activity", { params: { days } }),
      ]);
      setOverview(ovRes.data);
      setActivity(actRes.data);
    } catch (err) {
      setError(err?.response?.data?.detail || "Failed to load live analytics from MongoDB.");
    } finally {
      setLoading(false);
    }
  }, [days]);

  useEffect(() => {
    loadAnalytics();
  }, [loadAnalytics]);

  const handleGenerateReport = async () => {
    setGenerating(true);
    setError("");
    try {
      const { data } = await api.get("/analytics/reports");
      setReport(data);
    } catch (err) {
      setError(err?.response?.data?.detail || "Failed to generate Groq AI report.");
    } finally {
      setGenerating(false);
    }
  };

  if (loading && !overview) {
    return (
      <div className="flex items-center justify-center h-64">
        <Spinner size="lg" />
      </div>
    );
  }

  const ov = overview || {
    total_emails: 0,
    high_priority_emails: 0,
    total_documents: 0,
    workflow_success_rate: 100,
    total_workflow_runs: 0,
    completed_tasks: 0,
    pending_tasks: 0,
    in_progress_tasks: 0,
    failed_tasks: 0,
  };

  const trend = (activity?.daily_trend || []).map((pt) => ({
    ...pt,
    label: pt.date.slice(5),
  }));

  const emailCategories = (activity?.email_categories || []).map((c, idx) => ({
    ...c,
    color: CATEGORY_COLORS[idx % CATEGORY_COLORS.length],
  }));

  const taskStatusData = (activity?.task_statuses || []).map((t) => ({
    name: t.name,
    value: t.count,
    color: TASK_COLORS[t.name] || "#94A3B8",
  }));

  return (
    <div className="space-y-6">
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-xl px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Overview metrics */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: "Emails Processed", value: ov.total_emails, sub: `${ov.high_priority_emails} high / critical` },
          { label: "Documents Analyzed", value: ov.total_documents, sub: "Extracted & stored in MongoDB" },
          {
            label: "Workflow Success Rate",
            value: `${ov.workflow_success_rate}%`,
            sub: `${ov.total_workflow_runs} total runs`,
          },
          { label: "Tasks Completed", value: ov.completed_tasks, sub: `${ov.pending_tasks} still pending` },
        ].map((s) => (
          <div key={s.label} className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm">
            <p className="text-xs text-slate-500 font-medium">{s.label}</p>
            <p className="text-2xl font-bold text-slate-900 mt-1">{s.value}</p>
            <p className="text-xs text-slate-400 mt-1">{s.sub}</p>
          </div>
        ))}
      </div>

      {/* Charts row 1 */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
          <SectionHeader
            title={`Activity – Last ${days} Days`}
            action={
              <div className="flex gap-1">
                {[7, 14, 30].map((d) => (
                  <button
                    key={d}
                    onClick={() => setDays(d)}
                    className={`px-2 py-1 text-xs rounded-md font-medium ${
                      days === d
                        ? "bg-indigo-600 text-white"
                        : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                    }`}
                  >
                    {d}d
                  </button>
                ))}
              </div>
            }
          />
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={trend} margin={{ left: -15 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#F1F5F9" />
              <XAxis dataKey="label" tick={{ fontSize: 11, fill: "#94A3B8" }} axisLine={false} tickLine={false} />
              <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#94A3B8" }} axisLine={false} tickLine={false} />
              <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8, border: "1px solid #E2E8F0" }} />
              <Bar dataKey="emails" name="Emails" fill="#6366F1" radius={[4, 4, 0, 0]} />
              <Bar dataKey="tasks" name="Tasks" fill="#10B981" radius={[4, 4, 0, 0]} />
              <Bar dataKey="documents" name="Docs" fill="#8B5CF6" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-5 shadow-sm min-w-0">
          <SectionHeader title="Email Category Distribution" />
          {emailCategories.every((c) => c.count === 0) ? (
            <EmptyState icon="📊" title="No classified emails yet" description="Process emails to populate category analytics." />
          ) : (
            <div className="flex flex-col sm:flex-row items-center gap-4">
              <div className="w-full sm:w-1/2">
                <ResponsiveContainer width="100%" height={180}>
                  <PieChart>
                    <Pie data={emailCategories} cx="50%" cy="50%" innerRadius={40} outerRadius={70} paddingAngle={2} dataKey="count">
                      {emailCategories.map((e, i) => (
                        <Cell key={i} fill={e.color} />
                      ))}
                    </Pie>
                    <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8 }} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="w-full sm:flex-1 space-y-2">
                {emailCategories.map((c) => (
                  <div key={c.name} className="flex items-center justify-between text-xs">
                    <div className="flex items-center gap-1.5">
                      <div className="h-2.5 w-2.5 rounded-full flex-shrink-0" style={{ backgroundColor: c.color }} />
                      <span className="text-slate-600">{c.name}</span>
                    </div>
                    <span className="font-semibold text-slate-800">{c.count}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Charts row 2 */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 sm:gap-6">
        <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-5 shadow-sm min-w-0">
          <SectionHeader title="Task Status Breakdown" />
          {taskStatusData.every((t) => t.value === 0) ? (
            <EmptyState icon="✅" title="No tasks recorded yet" description="Create tasks or run workflows to track progress." />
          ) : (
            <div className="flex flex-col sm:flex-row items-center gap-4 sm:gap-6">
              <div className="w-full sm:w-[45%]">
                <ResponsiveContainer width="100%" height={160}>
                  <PieChart>
                    <Pie data={taskStatusData} cx="50%" cy="50%" innerRadius={35} outerRadius={65} paddingAngle={2} dataKey="value">
                      {taskStatusData.map((e, i) => (
                        <Cell key={i} fill={e.color} />
                      ))}
                    </Pie>
                    <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8 }} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="w-full sm:flex-1 space-y-2">
                {taskStatusData.map((t) => (
                  <div key={t.name} className="flex items-center justify-between text-xs">
                    <div className="flex items-center gap-2">
                      <div className="h-2 w-2 rounded-full" style={{ backgroundColor: t.color }} />
                      <span className="text-slate-600">{t.name}</span>
                    </div>
                    <span className="font-semibold text-slate-800">{t.value}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* AI Summary */}
        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
          <SectionHeader
            title="Groq AI Executive Summary"
            action={
              <Button size="sm" onClick={handleGenerateReport} disabled={generating}>
                {generating ? "Generating…" : "🤖 Generate Report"}
              </Button>
            }
          />
          {generating ? (
            <div className="flex items-center justify-center py-12">
              <Spinner size="lg" />
            </div>
          ) : report ? (
            <div className="space-y-4">
              <p className="text-sm text-slate-700 leading-relaxed">{report.executive_summary}</p>
              <div>
                <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2">Highlights</p>
                <ul className="space-y-1">
                  {report.highlights.map((h, i) => (
                    <li key={i} className="text-xs text-slate-600 flex gap-2">
                      <span className="text-indigo-500">●</span>
                      {h}
                    </li>
                  ))}
                </ul>
              </div>
              <div>
                <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2">
                  Recommendations
                </p>
                <ul className="space-y-1">
                  {report.recommendations.map((r, i) => (
                    <li key={i} className="text-xs text-slate-600 flex gap-2">
                      <span className="text-emerald-500">→</span>
                      {r}
                    </li>
                  ))}
                </ul>
              </div>
              <p className="text-[10px] text-slate-400">
                AI Provider: <strong>{report.ai_provider}</strong> · Generated {new Date(report.generated_at).toLocaleTimeString()}
              </p>
            </div>
          ) : (
            <div className="flex items-center justify-center py-12 text-center">
              <div>
                <p className="text-3xl mb-2">🤖</p>
                <p className="text-sm text-slate-600 font-medium">Generate Live Groq AI Report</p>
                <p className="text-xs text-slate-400 mt-1">
                  Analyzes your real MongoDB metrics to produce executive insights & action items.
                </p>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
