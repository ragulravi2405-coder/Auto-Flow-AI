import React, { useEffect, useState, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import {
  KPICard,
  SectionHeader,
  Button,
  Badge,
  Spinner,
  EmptyState,
} from "../components/common/index.jsx";
import api from "../services/api";
import { relativeTime, URGENCY_COLORS, SEVERITY_ICONS } from "../utils/helpers";

const PIE_COLORS = ["#6366F1", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6", "#3B82F6"];

export default function Dashboard() {
  const navigate = useNavigate();
  const [overview, setOverview] = useState(null);
  const [activityChart, setActivityChart] = useState(null);
  const [emails, setEmails] = useState([]);
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [seeding, setSeeding] = useState(false);
  const [error, setError] = useState("");

  const fetchAll = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [ovRes, actRes, emRes, logRes] = await Promise.all([
        api.get("/analytics/overview"),
        api.get("/analytics/activity", { params: { days: 7 } }),
        api.get("/emails", { params: { page_size: 5 } }),
        api.get("/activity", { params: { page_size: 6 } }),
      ]);
      setOverview(ovRes.data);
      setActivityChart(actRes.data);
      setEmails(emRes.data.items || []);
      setLogs(logRes.data.items || []);
    } catch (err) {
      setError(
        err?.response?.data?.detail ||
          "Failed to load live dashboard data from MongoDB. Check that the backend server is running."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchAll();
  }, [fetchAll]);

  const handleSeedStarterData = async () => {
    setSeeding(true);
    setError("");
    try {
      await api.post("/analytics/seed-demo");
      await fetchAll();
    } catch (err) {
      setError(err?.response?.data?.detail || "Failed to seed starter data.");
    } finally {
      setSeeding(false);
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
    active_workflows: 0,
    workflow_success_rate: 100,
    pending_tasks: 0,
    in_progress_tasks: 0,
    completed_tasks: 0,
  };

  const trend = (activityChart?.daily_trend || []).map((pt) => ({
    ...pt,
    label: pt.date.slice(5),
  }));

  const categories = (activityChart?.email_categories || []).map((cat, idx) => ({
    ...cat,
    color: PIE_COLORS[idx % PIE_COLORS.length],
  }));

  const isWorkspaceEmpty =
    ov.total_emails === 0 && ov.total_documents === 0 && ov.active_workflows === 0;

  return (
    <div className="space-y-6">
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-xl px-4 py-3 flex items-center justify-between gap-3">
          <p className="text-sm text-red-700">{error}</p>
          <Button size="sm" variant="secondary" onClick={fetchAll}>
            Retry
          </Button>
        </div>
      )}

      {isWorkspaceEmpty && !error && (
        <div className="bg-indigo-50 border border-indigo-200 rounded-xl px-5 py-4 flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-sm font-semibold text-indigo-900">
              Your MongoDB workspace is connected and ready!
            </p>
            <p className="text-xs text-indigo-700 mt-0.5">
              Seed starter emails, workflows, and tasks (processed live by Groq AI) or start adding your own.
            </p>
          </div>
          <Button size="sm" onClick={handleSeedStarterData} disabled={seeding}>
            {seeding ? "Seeding with Groq AI…" : "✨ Seed Starter Data"}
          </Button>
        </div>
      )}

      {/* KPI Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
        <KPICard
          title="Total Emails"
          value={ov.total_emails}
          subtitle={`${ov.high_priority_emails} high / critical priority`}
          color="indigo"
          icon={
            <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
            </svg>
          }
        />
        <KPICard
          title="Docs Processed"
          value={ov.total_documents}
          subtitle="PDFs analyzed with Groq AI"
          color="violet"
          icon={
            <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
          }
        />
        <KPICard
          title="Active Workflows"
          value={ov.active_workflows}
          subtitle={`${ov.workflow_success_rate}% success rate`}
          color="emerald"
          icon={
            <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            </svg>
          }
        />
        <KPICard
          title="Pending Tasks"
          value={ov.pending_tasks}
          subtitle={`${ov.in_progress_tasks} in progress · ${ov.completed_tasks} done`}
          color="amber"
          icon={
            <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" />
            </svg>
          }
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 sm:gap-6">
        {/* Activity Trend Chart */}
        <div className="lg:col-span-2 bg-white border border-slate-200 rounded-xl p-4 sm:p-5 shadow-sm min-w-0">
          <SectionHeader
            title="7-Day Activity Trend"
            subtitle="Live MongoDB data: emails, documents, workflows & tasks"
            action={
              <Button variant="ghost" size="sm" onClick={fetchAll}>
                ↻ Refresh
              </Button>
            }
          />
          <ResponsiveContainer width="100%" height={220}>
            <AreaChart data={trend} margin={{ top: 5, right: 10, bottom: 0, left: -10 }}>
              <defs>
                <linearGradient id="gEmails" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#6366F1" stopOpacity={0.15} />
                  <stop offset="95%" stopColor="#6366F1" stopOpacity={0} />
                </linearGradient>
                <linearGradient id="gTasks" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#10B981" stopOpacity={0.15} />
                  <stop offset="95%" stopColor="#10B981" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#F1F5F9" />
              <XAxis dataKey="label" tick={{ fontSize: 11, fill: "#94A3B8" }} axisLine={false} tickLine={false} />
              <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#94A3B8" }} axisLine={false} tickLine={false} />
              <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8, border: "1px solid #E2E8F0" }} />
              <Area type="monotone" dataKey="emails" stroke="#6366F1" strokeWidth={2} fill="url(#gEmails)" name="Emails" />
              <Area type="monotone" dataKey="tasks" stroke="#10B981" strokeWidth={2} fill="url(#gTasks)" name="Tasks" />
              <Area type="monotone" dataKey="workflows" stroke="#F59E0B" strokeWidth={1.5} fill="none" name="Workflows" strokeDasharray="4 2" />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        {/* Email Category Pie */}
        <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-5 shadow-sm min-w-0">
          <SectionHeader title="Email Categories" />
          {categories.every((c) => c.count === 0) ? (
            <EmptyState icon="📊" title="No email data yet" description="Add an email to see live category analytics." />
          ) : (
            <>
              <ResponsiveContainer width="100%" height={160}>
                <PieChart>
                  <Pie data={categories} cx="50%" cy="50%" innerRadius={45} outerRadius={70} paddingAngle={2} dataKey="count">
                    {categories.map((entry, i) => (
                      <Cell key={i} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8 }} />
                </PieChart>
              </ResponsiveContainer>
              <div className="space-y-1.5 mt-2">
                {categories.slice(0, 6).map((cat) => (
                  <div key={cat.name} className="flex items-center justify-between text-xs">
                    <div className="flex items-center gap-1.5">
                      <div className="h-2 w-2 rounded-full" style={{ backgroundColor: cat.color }} />
                      <span className="text-slate-600">{cat.name}</span>
                    </div>
                    <span className="font-medium text-slate-800">{cat.count}</span>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 sm:gap-6">
        {/* Recent Emails */}
        <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-5 shadow-sm min-w-0">
          <SectionHeader
            title="Recent Emails"
            action={
              <Button variant="ghost" size="sm" onClick={() => navigate("/emails")}>
                View all →
              </Button>
            }
          />
          {emails.length === 0 ? (
            <EmptyState icon="✉️" title="No emails yet" description="Add an email in AI Email Intelligence to classify it with Groq AI." />
          ) : (
            <div className="space-y-3">
              {emails.map((email) => (
                <button
                  key={email.id}
                  onClick={() => navigate("/emails")}
                  className="w-full text-left flex items-start gap-3 p-3 rounded-lg hover:bg-slate-50 transition-colors"
                >
                  <div className="h-8 w-8 rounded-full bg-indigo-100 text-indigo-700 flex items-center justify-center text-xs font-bold flex-shrink-0">
                    {(email.sender || "?")[0].toUpperCase()}
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-slate-800 truncate">{email.subject}</p>
                    <p className="text-xs text-slate-500 truncate">{email.sender}</p>
                  </div>
                  <div className="flex flex-col items-end gap-1">
                    <Badge className={URGENCY_COLORS[email.urgency]}>{email.urgency}</Badge>
                    <span className="text-[10px] text-slate-400">{relativeTime(email.created_at)}</span>
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Recent Activity */}
        <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-5 shadow-sm min-w-0">
          <SectionHeader
            title="Recent Activity"
            action={
              <Button variant="ghost" size="sm" onClick={() => navigate("/activity")}>
                View all →
              </Button>
            }
          />
          {logs.length === 0 ? (
            <EmptyState icon="🔔" title="No activity yet" description="Actions across emails, PDFs, workflows, and tasks appear here." />
          ) : (
            <div className="space-y-3">
              {logs.map((item) => (
                <div key={item.id} className="flex items-start gap-2.5">
                  <span className="text-base">{SEVERITY_ICONS[item.severity] || "ℹ️"}</span>
                  <div className="flex-1 min-w-0">
                    <p className="text-xs text-slate-700 leading-relaxed">{item.message}</p>
                    <p className="text-[10px] text-slate-400 mt-0.5">{relativeTime(item.created_at)}</p>
                  </div>
                  {!item.is_read && <div className="h-2 w-2 rounded-full bg-indigo-500 mt-1 flex-shrink-0" />}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
