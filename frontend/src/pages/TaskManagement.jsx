import React, { useState, useEffect, useCallback } from "react";
import {
  SectionHeader,
  Button,
  Badge,
  SearchInput,
  SelectFilter,
  EmptyState,
  Modal,
  Spinner,
} from "../components/common/index.jsx";
import api from "../services/api";
import { relativeTime, STATUS_COLORS, PRIORITY_COLORS } from "../utils/helpers";

const STATUS_OPTIONS = [
  { value: "Pending", label: "Pending" },
  { value: "In Progress", label: "In Progress" },
  { value: "Completed", label: "Completed" },
  { value: "Failed", label: "Failed" },
];
const PRIORITY_OPTIONS = [
  { value: "Critical", label: "Critical" },
  { value: "High", label: "High" },
  { value: "Medium", label: "Medium" },
  { value: "Low", label: "Low" },
];

export default function TaskManagement() {
  const [tasks, setTasks] = useState([]);
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [priority, setPriority] = useState("");
  const [loading, setLoading] = useState(true);
  const [createOpen, setCreateOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [feedback, setFeedback] = useState("");
  const [error, setError] = useState("");
  const [newTask, setNewTask] = useState({
    title: "",
    description: "",
    priority: "Medium",
    status: "Pending",
    department: "Operations",
    due_date: "",
  });

  const fetchTasks = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const { data } = await api.get("/tasks", { params: { page_size: 100 } });
      setTasks(data.items || []);
    } catch (err) {
      setError(err?.response?.data?.detail || "Failed to load tasks from MongoDB.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchTasks();
  }, [fetchTasks]);

  const showToast = (msg) => {
    setFeedback(msg);
    setTimeout(() => setFeedback(""), 3500);
  };

  const updateStatus = async (id, nextStatus) => {
    setError("");
    try {
      const { data } = await api.patch(`/tasks/${id}`, { status: nextStatus });
      setTasks((prev) => prev.map((t) => (t.id === id ? data : t)));
      showToast(`Task updated to "${nextStatus}".`);
    } catch (err) {
      setError(err?.response?.data?.detail || "Failed to update task status.");
    }
  };

  const deleteTask = async (id) => {
    if (!window.confirm("Delete this task?")) return;
    setError("");
    try {
      await api.delete(`/tasks/${id}`);
      setTasks((prev) => prev.filter((t) => t.id !== id));
      showToast("Task deleted from MongoDB.");
    } catch (err) {
      setError(err?.response?.data?.detail || "Failed to delete task.");
    }
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    if (!newTask.title.trim()) return;
    setSaving(true);
    setError("");
    try {
      const payload = {
        title: newTask.title.trim(),
        description: newTask.description.trim(),
        priority: newTask.priority,
        status: newTask.status,
        department: newTask.department.trim() || "Operations",
        due_date: newTask.due_date ? new Date(newTask.due_date).toISOString() : null,
      };
      const { data } = await api.post("/tasks", payload);
      setTasks((prev) => [data, ...prev]);
      setCreateOpen(false);
      setNewTask({
        title: "",
        description: "",
        priority: "Medium",
        status: "Pending",
        department: "Operations",
        due_date: "",
      });
      showToast("Task created and saved to MongoDB!");
    } catch (err) {
      setError(err?.response?.data?.detail || "Failed to create task.");
    } finally {
      setSaving(false);
    }
  };

  const filtered = tasks.filter(
    (t) =>
      (!status || t.status === status) &&
      (!priority || t.priority === priority) &&
      (!search ||
        t.title.toLowerCase().includes(search.toLowerCase()) ||
        (t.description || "").toLowerCase().includes(search.toLowerCase()))
  );

  const stats = {
    pending: tasks.filter((t) => t.status === "Pending").length,
    inProgress: tasks.filter((t) => t.status === "In Progress").length,
    completed: tasks.filter((t) => t.status === "Completed").length,
    critical: tasks.filter((t) => t.priority === "Critical").length,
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
          { label: "Pending", value: stats.pending, color: "bg-slate-100 text-slate-700" },
          { label: "In Progress", value: stats.inProgress, color: "bg-blue-50 text-blue-700" },
          { label: "Completed", value: stats.completed, color: "bg-emerald-50 text-emerald-700" },
          { label: "Critical", value: stats.critical, color: "bg-red-50 text-red-700" },
        ].map((s) => (
          <div key={s.label} className={`rounded-xl p-4 border border-slate-200 ${s.color}`}>
            <p className="text-xs font-medium opacity-80">{s.label}</p>
            <p className="text-2xl font-bold mt-1">{s.value}</p>
          </div>
        ))}
      </div>

      <div className="bg-white border border-slate-200 rounded-xl shadow-sm">
        <div className="p-4 border-b border-slate-100 space-y-3">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-sm sm:text-base font-semibold text-slate-900">All Tasks</h2>
            <Button size="sm" onClick={() => setCreateOpen(true)}>
              + Create Task
            </Button>
          </div>
          <div className="flex flex-col sm:flex-row gap-2">
            <div className="w-full sm:w-56">
              <SearchInput value={search} onChange={setSearch} placeholder="Search tasks…" />
            </div>
            <div className="grid grid-cols-2 sm:flex gap-2">
              <SelectFilter value={status} onChange={setStatus} options={STATUS_OPTIONS} placeholder="All statuses" />
              <SelectFilter value={priority} onChange={setPriority} options={PRIORITY_OPTIONS} placeholder="All priorities" />
            </div>
          </div>
        </div>

        <div className="divide-y divide-slate-100">
          {loading ? (
            <div className="flex justify-center py-12">
              <Spinner />
            </div>
          ) : filtered.length === 0 ? (
            <EmptyState icon="✅" title="No tasks found" description="Create a task or run a workflow to auto-generate tasks." />
          ) : (
            filtered.map((task) => (
              <div key={task.id} className="px-4 sm:px-5 py-4 flex flex-col sm:flex-row sm:items-start gap-3 sm:gap-4 hover:bg-slate-50 transition-colors">
                <div className="flex items-start gap-3 flex-1 min-w-0">
                  <div
                    className={`h-2 w-2 rounded-full mt-2 flex-shrink-0 ${
                      task.priority === "Critical"
                        ? "bg-red-500"
                        : task.priority === "High"
                        ? "bg-orange-400"
                        : task.priority === "Medium"
                        ? "bg-yellow-400"
                        : "bg-green-400"
                    }`}
                  />
                  <div className="flex-1 min-w-0">
                    <div className="flex items-start gap-2 flex-wrap">
                      <p
                        className={`text-sm font-medium break-words ${
                          task.status === "Completed" ? "line-through text-slate-400" : "text-slate-800"
                        }`}
                      >
                        {task.title}
                      </p>
                      {task.source_type === "workflow" && (
                        <span className="text-[10px] bg-indigo-50 text-indigo-600 border border-indigo-100 px-1.5 py-0.5 rounded font-medium flex-shrink-0">
                          Auto
                        </span>
                      )}
                    </div>
                    {task.description && (
                      <p className="text-xs text-slate-500 mt-0.5 line-clamp-2">{task.description}</p>
                    )}
                    <div className="flex items-center gap-2 mt-2 flex-wrap">
                      <Badge className={PRIORITY_COLORS[task.priority]}>{task.priority}</Badge>
                      <span className="text-xs text-slate-400">{task.department}</span>
                      <span className="text-xs text-slate-400">· {relativeTime(task.created_at)}</span>
                      {task.due_date && (
                        <span className="text-xs text-amber-600">
                          · Due {new Date(task.due_date).toLocaleDateString()}
                        </span>
                      )}
                    </div>
                  </div>
                </div>
                <div className="flex items-center justify-between sm:justify-end gap-2 pl-5 sm:pl-0 flex-shrink-0">
                  <Badge className={STATUS_COLORS[task.status]}>{task.status}</Badge>
                  <div className="flex items-center gap-2">
                    <select
                      value={task.status}
                      onChange={(e) => updateStatus(task.id, e.target.value)}
                      className="text-xs border border-slate-200 rounded-md bg-white px-2 py-1.5 focus:outline-none focus:ring-1 focus:ring-indigo-500 text-slate-600"
                    >
                      {STATUS_OPTIONS.map((o) => (
                        <option key={o.value} value={o.value}>
                          {o.label}
                        </option>
                      ))}
                    </select>
                    <button
                      type="button"
                      onClick={() => deleteTask(task.id)}
                      title="Delete task"
                      className="p-1.5 text-slate-400 hover:text-red-600 rounded-md hover:bg-red-50 transition-colors text-xs"
                    >
                      🗑
                    </button>
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      </div>

      <Modal open={createOpen} onClose={() => setCreateOpen(false)} title="Create New Task">
        <form onSubmit={handleCreate} className="space-y-3">
          <input
            required
            className="w-full border border-slate-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
            placeholder="Task title"
            value={newTask.title}
            onChange={(e) => setNewTask({ ...newTask, title: e.target.value })}
          />
          <textarea
            rows={3}
            className="w-full border border-slate-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 resize-none"
            placeholder="Description…"
            value={newTask.description}
            onChange={(e) => setNewTask({ ...newTask, description: e.target.value })}
          />
          <div className="grid grid-cols-2 gap-3">
            <select
              className="border border-slate-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 bg-white"
              value={newTask.priority}
              onChange={(e) => setNewTask({ ...newTask, priority: e.target.value })}
            >
              {PRIORITY_OPTIONS.map((o) => (
                <option key={o.value} value={o.value}>
                  {o.label}
                </option>
              ))}
            </select>
            <input
              className="border border-slate-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
              placeholder="Department"
              value={newTask.department}
              onChange={(e) => setNewTask({ ...newTask, department: e.target.value })}
            />
          </div>
          <div>
            <label className="text-xs text-slate-500 block mb-1">Due Date (optional)</label>
            <input
              type="date"
              value={newTask.due_date}
              onChange={(e) => setNewTask({ ...newTask, due_date: e.target.value })}
              className="w-full border border-slate-200 rounded-lg px-3 py-2 text-sm"
            />
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setCreateOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={saving}>
              {saving ? "Creating…" : "Create Task"}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
