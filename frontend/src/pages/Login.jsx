import React, { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import api, { extractApiError } from "../services/api";

export default function Login() {
  const { login, register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ email: "", password: "" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [quickLoading, setQuickLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await login(form.email, form.password);
      navigate("/");
    } catch (err) {
      setError(
        extractApiError(
          err,
          "Could not sign in. Verify your credentials and try again."
        )
      );
    } finally {
      setLoading(false);
    }
  };

  // Real one-click workspace access: logs in or registers a real MongoDB account + seeds starter data
  const handleQuickStart = async () => {
    setError("");
    setQuickLoading(true);
    const demoCreds = {
      name: "Rahul Admin",
      email: "admin@autoflow.ai",
      password: "AutoFlow123!",
      department: "Operations",
      role: "admin",
    };
    try {
      try {
        await login(demoCreds.email, demoCreds.password);
      } catch (loginErr) {
        if (loginErr?.response?.status === 401) {
          await register(demoCreds);
          try {
            await api.post("/analytics/seed-demo");
          } catch {
            // Non-blocking if already seeded
          }
        } else {
          throw loginErr;
        }
      }
      navigate("/");
    } catch (err) {
      setError(
        extractApiError(
          err,
          "Could not reach the backend server. Please wait a moment and try again."
        )
      );
    } finally {
      setQuickLoading(false);
    }
  };

  return (
    <div className="min-h-[100dvh] bg-gradient-to-br from-slate-50 to-indigo-50 flex items-center justify-center p-4">
      <div className="w-full max-w-sm">
        <div className="text-center mb-5 sm:mb-6">
          <img
            src="/logo.png"
            alt="AI AutoFlow"
            className="h-20 sm:h-24 w-auto mx-auto object-contain mix-blend-multiply mb-2"
          />
          <p className="text-sm text-slate-500">Sign in to your live workspace</p>
        </div>

        <div className="bg-white border border-slate-200 rounded-2xl shadow-sm p-5 sm:p-8">
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="text-xs font-medium text-slate-600 block mb-1.5">
                Email Address
              </label>
              <input
                type="email"
                required
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
                placeholder="admin@autoflow.ai"
                className="w-full border border-slate-200 rounded-lg px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />
            </div>
            <div>
              <label className="text-xs font-medium text-slate-600 block mb-1.5">
                Password
              </label>
              <input
                type="password"
                required
                value={form.password}
                onChange={(e) => setForm({ ...form, password: e.target.value })}
                placeholder="••••••••"
                className="w-full border border-slate-200 rounded-lg px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />
            </div>

            {error && (
              <p className="text-xs text-red-600 bg-red-50 border border-red-100 rounded-lg px-3 py-2">
                {error}
              </p>
            )}

            <button
              type="submit"
              disabled={loading || quickLoading}
              className="w-full bg-indigo-600 text-white rounded-lg py-2.5 text-sm font-semibold hover:bg-indigo-700 transition-colors disabled:opacity-50"
            >
              {loading ? "Signing in…" : "Sign In"}
            </button>
          </form>

          <div className="relative my-5">
            <div className="absolute inset-0 flex items-center">
              <div className="w-full border-t border-slate-200" />
            </div>
            <div className="relative flex justify-center">
              <span className="bg-white px-3 text-xs text-slate-400">or</span>
            </div>
          </div>

          <button
            type="button"
            onClick={handleQuickStart}
            disabled={loading || quickLoading}
            className="w-full border-2 border-dashed border-indigo-200 text-indigo-600 rounded-lg py-2.5 text-sm font-semibold hover:bg-indigo-50 transition-colors disabled:opacity-50"
          >
            {quickLoading ? "Connecting to MongoDB & Groq AI…" : "🚀 Quick Sign In (Live Admin Account)"}
          </button>

          <p className="text-center text-xs text-slate-500 mt-5">
            No account?{" "}
            <Link to="/register" className="text-indigo-600 font-medium hover:underline">
              Create one
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
