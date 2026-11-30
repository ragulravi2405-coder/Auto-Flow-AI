import React, { useState, useEffect, useCallback } from "react";
import {
  SectionHeader,
  Button,
  SearchInput,
  SelectFilter,
  Spinner,
} from "../components/common/index.jsx";
import api from "../services/api";
import { relativeTime, SEVERITY_ICONS } from "../utils/helpers";

const SEV_OPTIONS = [
  { value: "error", label: "Error" },
  { value: "warning", label: "Warning" },
  { value: "info", label: "Info" },
];
const TYPE_OPTIONS = [
  { value: "email", label: "Email" },
  { value: "document", label: "Document" },
  { value: "workflow", label: "Workflow" },
  { value: "task", label: "Task" },
  { value: "analytics", label: "Analytics" },
  { value: "user", label: "User" },
];
const SEV_BADGE = {
  error: "bg-red-100 text-red-700",
  warning: "bg-amber-100 text-amber-700",
  info: "bg-blue-100 text-blue-700",
};

export default function ActivityLogs() {
  const [search, setSearch] = useState("");
  const [severity, setSeverity] = useState("");
  const [resType, setResType] = useState("");
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchLogs = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const { data } = await api.get("/activity", { params: { page_size: 100 } });
      setLogs(data.items || []);
    } catch (err) {
      setError(err?.response?.data?.detail || "Failed to load activity logs from MongoDB.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchLogs();
  }, [fetchLogs]);

  const markAllRead = async () => {
    try {
      await api.post("/activity/read-all");
      setLogs((prev) => prev.map((l) => ({ ...l, is_read: true })));
    } catch (err) {
      setError(err?.response?.data?.detail || "Failed to mark notifications read.");
    }
  };

  const markOneRead = async (id) => {
    try {
      await api.patch(`/activity/${id}/read`);
      setLogs((prev) => prev.map((l) => (l.id === id ? { ...l, is_read: true } : l)));
    } catch {
      // ignore
    }
  };

  const filtered = logs.filter(
    (l) =>
      (!severity || l.severity === severity) &&
      (!resType || l.resource_type === resType) &&
      (!search ||
        l.message.toLowerCase().includes(search.toLowerCase()) ||
        (l.actor_name || "").toLowerCase().includes(search.toLowerCase()))
  );

  const unreadCount = logs.filter((l) => !l.is_read).length;

  return (
    <div className="space-y-6">
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-xl px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <div className="bg-white border border-slate-200 rounded-xl shadow-sm">
        <div className="p-4 border-b border-slate-100 space-y-3">
          <div className="flex items-center justify-between gap-2 flex-wrap">
            <div className="flex items-center gap-2">
              <h2 className="text-sm sm:text-base font-semibold text-slate-900">Activity Logs</h2>
              {unreadCount > 0 && (
                <span className="text-xs bg-indigo-100 text-indigo-700 px-2 py-0.5 rounded-full font-medium">
                  {unreadCount} unread
                </span>
              )}
            </div>
            {unreadCount > 0 && (
              <Button size="sm" variant="secondary" onClick={markAllRead}>
                Mark all read
              </Button>
            )}
          </div>
          <div className="flex flex-col sm:flex-row gap-2">
            <div className="w-full sm:w-56">
              <SearchInput value={search} onChange={setSearch} placeholder="Search logs…" />
            </div>
            <div className="grid grid-cols-2 sm:flex gap-2">
              <SelectFilter value={severity} onChange={setSeverity} options={SEV_OPTIONS} placeholder="All severity" />
              <SelectFilter value={resType} onChange={setResType} options={TYPE_OPTIONS} placeholder="All types" />
            </div>
          </div>
        </div>

        <div className="divide-y divide-slate-100">
          {loading ? (
            <div className="flex justify-center py-12">
              <Spinner />
            </div>
          ) : filtered.length === 0 ? (
            <div className="flex items-center justify-center py-16 text-center">
              <div>
                <p className="text-4xl mb-2">🔔</p>
                <p className="text-sm font-medium text-slate-600">No activity logs yet</p>
                <p className="text-xs text-slate-400 mt-1">
                  Events from AI classification, PDF uploads, workflows, and tasks will appear here.
                </p>
              </div>
            </div>
          ) : (
            filtered.map((log) => (
              <div
                key={log.id}
                onClick={() => !log.is_read && markOneRead(log.id)}
                className={`flex items-start gap-4 px-5 py-4 hover:bg-slate-50 transition-colors cursor-pointer ${
                  !log.is_read ? "bg-indigo-50/40" : ""
                }`}
              >
                <span className="text-lg flex-shrink-0 mt-0.5">{SEVERITY_ICONS[log.severity] || "ℹ️"}</span>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="text-xs font-semibold text-slate-700">{log.actor_name}</span>
                    <span className={`text-[10px] px-2 py-0.5 rounded-full font-medium ${SEV_BADGE[log.severity] || SEV_BADGE.info}`}>
                      {log.severity}
                    </span>
                    <span className="text-[10px] text-slate-400 capitalize">{log.resource_type}</span>
                  </div>
                  <p className="text-sm text-slate-700 mt-0.5">{log.message}</p>
                  <p className="text-[10px] text-slate-400 mt-1">{relativeTime(log.created_at)}</p>
                </div>
                {!log.is_read && <div className="h-2 w-2 rounded-full bg-indigo-500 mt-2 flex-shrink-0" />}
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
