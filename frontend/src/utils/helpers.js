// Shared utility functions
export function formatDate(dateStr) {
  if (!dateStr) return "—";
  return new Date(dateStr).toLocaleDateString("en-IN", {
    day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit",
  });
}

export function relativeTime(dateStr) {
  if (!dateStr) return "—";
  const diff = Date.now() - new Date(dateStr).getTime();
  const mins = Math.floor(diff / 60000);
  if (mins < 1) return "just now";
  if (mins < 60) return `${mins}m ago`;
  const hrs = Math.floor(mins / 60);
  if (hrs < 24) return `${hrs}h ago`;
  return `${Math.floor(hrs / 24)}d ago`;
}

export const URGENCY_COLORS = {
  Critical: "bg-red-100 text-red-700 border-red-200",
  High: "bg-orange-100 text-orange-700 border-orange-200",
  Medium: "bg-yellow-100 text-yellow-700 border-yellow-200",
  Low: "bg-green-100 text-green-700 border-green-200",
};

export const STATUS_COLORS = {
  New: "bg-blue-100 text-blue-700",
  Classified: "bg-indigo-100 text-indigo-700",
  "In Review": "bg-yellow-100 text-yellow-700",
  Resolved: "bg-green-100 text-green-700",
  Pending: "bg-slate-100 text-slate-600",
  "In Progress": "bg-blue-100 text-blue-700",
  Completed: "bg-green-100 text-green-700",
  Failed: "bg-red-100 text-red-700",
  Processed: "bg-green-100 text-green-700",
  Uploaded: "bg-blue-100 text-blue-700",
};

export const PRIORITY_COLORS = {
  Critical: "bg-red-100 text-red-700 border-red-200",
  High: "bg-orange-100 text-orange-700",
  Medium: "bg-yellow-100 text-yellow-700",
  Low: "bg-green-100 text-green-700",
};

export const CATEGORY_COLORS = {
  Complaint: "bg-red-100 text-red-700",
  Payment: "bg-amber-100 text-amber-700",
  Sales: "bg-emerald-100 text-emerald-700",
  "Technical Issue": "bg-indigo-100 text-indigo-700",
  "Customer Support": "bg-blue-100 text-blue-700",
  "General Enquiry": "bg-purple-100 text-purple-700",
};

export const SEVERITY_ICONS = {
  error: "❌",
  warning: "⚠️",
  info: "ℹ️",
};
