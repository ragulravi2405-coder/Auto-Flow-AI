import React, { useState, useEffect, useCallback } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";
import api from "../../services/api";
import { relativeTime, SEVERITY_ICONS } from "../../utils/helpers";

const PAGE_TITLES = {
  "/": "Overview",
  "/emails": "AI Email Intelligence",
  "/documents": "Document Processing",
  "/workflows": "Workflow Automation",
  "/tasks": "Task Management",
  "/analytics": "Analytics",
  "/activity": "Activity Logs",
  "/settings": "Settings",
};

export default function TopNav({ onMenuClick }) {
  const { user } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [notifOpen, setNotifOpen] = useState(false);
  const [notifications, setNotifications] = useState([]);

  const loadNotifications = useCallback(async () => {
    try {
      const { data } = await api.get("/activity", { params: { page_size: 6 } });
      setNotifications(data.items || []);
    } catch {
      // Silently fail if unauthenticated or offline
    }
  }, []);

  useEffect(() => {
    loadNotifications();
  }, [loadNotifications, location.pathname]);

  const unread = notifications.filter((a) => !a.is_read).length;
  const title = PAGE_TITLES[location.pathname] || "AutoFlow AI";

  return (
    <header className="h-14 bg-white border-b border-slate-200 flex items-center px-3 sm:px-4 gap-2 sm:gap-4 sticky top-0 z-20">
      {/* Mobile menu button */}
      <button
        type="button"
        onClick={onMenuClick}
        aria-label="Open navigation menu"
        className="lg:hidden p-2 -ml-1 rounded-lg text-slate-600 hover:bg-slate-100 flex-shrink-0"
      >
        <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
        </svg>
      </button>

      <h1 className="text-sm font-semibold text-slate-900 flex-1 min-w-0 truncate">{title}</h1>

      <div className="flex items-center gap-2 sm:gap-3 flex-shrink-0">
        <span className="hidden md:inline-flex items-center gap-1.5 text-xs font-medium text-emerald-700 bg-emerald-50 border border-emerald-200 px-2.5 py-1 rounded-full">
          <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
          Live · MongoDB + Groq AI
        </span>

        {/* Notification bell */}
        <div className="relative">
          <button
            type="button"
            onClick={() => {
              const next = !notifOpen;
              setNotifOpen(next);
              if (next) loadNotifications();
            }}
            className="relative p-2 rounded-lg text-slate-500 hover:bg-slate-100 transition-colors"
            aria-label="Notifications"
          >
            <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9" />
            </svg>
            {unread > 0 && (
              <span className="absolute top-1 right-1 h-4 w-4 bg-red-500 text-white text-[10px] font-bold rounded-full flex items-center justify-center">
                {unread > 9 ? "9+" : unread}
              </span>
            )}
          </button>

          {notifOpen && (
            <>
              <div className="fixed inset-0 z-40" onClick={() => setNotifOpen(false)} />
              <div className="fixed sm:absolute left-3 right-3 sm:left-auto sm:right-0 top-14 sm:top-10 sm:w-80 bg-white border border-slate-200 rounded-xl shadow-lg z-50">
                <div className="px-4 py-3 border-b border-slate-100 flex items-center justify-between">
                  <p className="text-sm font-semibold text-slate-900">Notifications</p>
                  {unread > 0 && (
                    <span className="text-[10px] bg-indigo-100 text-indigo-700 px-2 py-0.5 rounded-full font-medium">
                      {unread} new
                    </span>
                  )}
                </div>
                <div className="max-h-72 overflow-y-auto divide-y divide-slate-100">
                  {notifications.length === 0 ? (
                    <p className="px-4 py-6 text-xs text-slate-400 text-center">No recent notifications.</p>
                  ) : (
                    notifications.map((item) => (
                      <div
                        key={item.id}
                        className={`px-4 py-3 ${!item.is_read ? "bg-indigo-50/50" : ""}`}
                      >
                        <p className="text-xs text-slate-700 leading-relaxed break-words">
                          <span className="mr-1">{SEVERITY_ICONS[item.severity] || "ℹ️"}</span>
                          {item.message}
                        </p>
                        <p className="text-[10px] text-slate-400 mt-1">{relativeTime(item.created_at)}</p>
                      </div>
                    ))
                  )}
                </div>
                <div className="px-4 py-2.5 border-t border-slate-100">
                  <button
                    type="button"
                    onClick={() => {
                      setNotifOpen(false);
                      navigate("/activity");
                    }}
                    className="text-xs text-indigo-600 hover:underline font-medium"
                  >
                    View all activity →
                  </button>
                </div>
              </div>
            </>
          )}
        </div>

        {/* User avatar */}
        <button
          type="button"
          onClick={() => navigate("/settings")}
          title={user?.name || "Account Settings"}
          className="h-8 w-8 rounded-full bg-indigo-100 text-indigo-700 flex items-center justify-center text-sm font-semibold hover:bg-indigo-200 transition-colors"
        >
          {(user?.name || "U")[0].toUpperCase()}
        </button>
      </div>
    </header>
  );
}
