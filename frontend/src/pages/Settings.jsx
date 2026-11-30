import React, { useState, useEffect } from "react";
import { Button } from "../components/common/index.jsx";
import { useAuth } from "../context/AuthContext";
import api, { checkBackendHealth } from "../services/api";

export default function Settings() {
  const { user, updateUser } = useAuth();
  const [profile, setProfile] = useState({
    name: user?.name || "",
    department: user?.department || "Operations",
  });
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState("");
  const [profileError, setProfileError] = useState("");

  const [passwords, setPasswords] = useState({ current_password: "", new_password: "" });
  const [pwSaving, setPwSaving] = useState(false);
  const [pwMsg, setPwMsg] = useState("");
  const [pwError, setPwError] = useState("");

  const [health, setHealth] = useState(null);

  useEffect(() => {
    setProfile({
      name: user?.name || "",
      department: user?.department || "Operations",
    });
  }, [user]);

  useEffect(() => {
    checkBackendHealth()
      .then(setHealth)
      .catch(() => setHealth({ status: "offline", database: "unreachable", ai_configured: false }));
  }, []);

  const handleSaveProfile = async (e) => {
    e.preventDefault();
    setSaving(true);
    setSavedMsg("");
    setProfileError("");
    try {
      const { data } = await api.patch("/auth/me", profile);
      updateUser(data);
      setSavedMsg("Profile updated in MongoDB Atlas!");
    } catch (err) {
      setProfileError(err?.response?.data?.detail || "Failed to update profile.");
    } finally {
      setSaving(false);
    }
  };

  const handleChangePassword = async (e) => {
    e.preventDefault();
    setPwSaving(true);
    setPwMsg("");
    setPwError("");
    try {
      const { data } = await api.post("/auth/change-password", passwords);
      setPwMsg(data.message || "Password updated!");
      setPasswords({ current_password: "", new_password: "" });
    } catch (err) {
      setPwError(err?.response?.data?.detail || "Failed to change password.");
    } finally {
      setPwSaving(false);
    }
  };

  return (
    <div className="max-w-2xl space-y-6">
      {/* Live Connection Status */}
      <div className="bg-white border border-slate-200 rounded-xl shadow-sm">
        <div className="px-6 py-4 border-b border-slate-100">
          <h3 className="text-sm font-semibold text-slate-900">Live Backend & AI Status</h3>
        </div>
        <div className="p-6 grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="bg-slate-50 rounded-lg p-3.5">
            <p className="text-[10px] font-medium text-slate-500 uppercase">FastAPI Backend</p>
            <div className="flex items-center gap-2 mt-1.5">
              <span
                className={`h-2.5 w-2.5 rounded-full ${
                  health?.status === "healthy" ? "bg-emerald-500" : "bg-amber-400"
                }`}
              />
              <span className="text-sm font-semibold text-slate-800 capitalize">
                {health ? health.status : "Checking…"}
              </span>
            </div>
          </div>
          <div className="bg-slate-50 rounded-lg p-3.5">
            <p className="text-[10px] font-medium text-slate-500 uppercase">MongoDB Atlas</p>
            <div className="flex items-center gap-2 mt-1.5">
              <span
                className={`h-2.5 w-2.5 rounded-full ${
                  health?.database === "connected" ? "bg-emerald-500" : "bg-red-500"
                }`}
              />
              <span className="text-sm font-semibold text-slate-800 capitalize">
                {health ? health.database : "Checking…"}
              </span>
            </div>
          </div>
          <div className="bg-slate-50 rounded-lg p-3.5">
            <p className="text-[10px] font-medium text-slate-500 uppercase">Groq AI LLM</p>
            <div className="flex items-center gap-2 mt-1.5">
              <span
                className={`h-2.5 w-2.5 rounded-full ${
                  health?.ai_configured ? "bg-emerald-500" : "bg-amber-400"
                }`}
              />
              <span className="text-sm font-semibold text-slate-800">
                {health ? (health.ai_configured ? "Connected" : "Fallback Mode") : "Checking…"}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Profile Settings */}
      <form onSubmit={handleSaveProfile} className="bg-white border border-slate-200 rounded-xl shadow-sm">
        <div className="px-6 py-4 border-b border-slate-100">
          <h3 className="text-sm font-semibold text-slate-900">Profile Settings</h3>
        </div>
        <div className="p-6 space-y-4">
          <div>
            <label className="text-xs font-medium text-slate-500 uppercase tracking-wide block mb-1.5">
              Full Name
            </label>
            <input
              type="text"
              required
              value={profile.name}
              onChange={(e) => setProfile({ ...profile, name: e.target.value })}
              className="w-full border border-slate-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
          <div>
            <label className="text-xs font-medium text-slate-500 uppercase tracking-wide block mb-1.5">
              Email Address
            </label>
            <input
              type="email"
              disabled
              value={user?.email || ""}
              className="w-full border border-slate-200 rounded-lg px-3 py-2 text-sm bg-slate-50 text-slate-500"
            />
          </div>
          <div>
            <label className="text-xs font-medium text-slate-500 uppercase tracking-wide block mb-1.5">
              Department
            </label>
            <input
              type="text"
              required
              value={profile.department}
              onChange={(e) => setProfile({ ...profile, department: e.target.value })}
              className="w-full border border-slate-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
          {savedMsg && <p className="text-xs text-emerald-700">✅ {savedMsg}</p>}
          {profileError && <p className="text-xs text-red-600">{profileError}</p>}
          <Button type="submit" disabled={saving}>
            {saving ? "Saving…" : "Save Profile"}
          </Button>
        </div>
      </form>

      {/* Change Password */}
      <form onSubmit={handleChangePassword} className="bg-white border border-slate-200 rounded-xl shadow-sm">
        <div className="px-6 py-4 border-b border-slate-100">
          <h3 className="text-sm font-semibold text-slate-900">Change Password</h3>
        </div>
        <div className="p-6 space-y-4">
          <div>
            <label className="text-xs font-medium text-slate-500 uppercase tracking-wide block mb-1.5">
              Current Password
            </label>
            <input
              type="password"
              required
              value={passwords.current_password}
              onChange={(e) => setPasswords({ ...passwords, current_password: e.target.value })}
              className="w-full border border-slate-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
          <div>
            <label className="text-xs font-medium text-slate-500 uppercase tracking-wide block mb-1.5">
              New Password (min. 8 characters)
            </label>
            <input
              type="password"
              required
              minLength={8}
              value={passwords.new_password}
              onChange={(e) => setPasswords({ ...passwords, new_password: e.target.value })}
              className="w-full border border-slate-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
          {pwMsg && <p className="text-xs text-emerald-700">✅ {pwMsg}</p>}
          {pwError && <p className="text-xs text-red-600">{pwError}</p>}
          <Button type="submit" variant="secondary" disabled={pwSaving}>
            {pwSaving ? "Updating…" : "Update Password"}
          </Button>
        </div>
      </form>

      {/* Account & Role */}
      <div className="bg-white border border-slate-200 rounded-xl shadow-sm">
        <div className="px-6 py-4 border-b border-slate-100">
          <h3 className="text-sm font-semibold text-slate-900">Account & Role</h3>
        </div>
        <div className="p-6">
          <div className="flex items-center gap-3">
            <div className="h-12 w-12 rounded-full bg-indigo-100 text-indigo-700 flex items-center justify-center text-lg font-bold">
              {(user?.name || "U")[0].toUpperCase()}
            </div>
            <div className="min-w-0">
              <p className="text-sm font-semibold text-slate-900 truncate">{user?.name}</p>
              <p className="text-xs text-slate-500 break-all">{user?.email}</p>
              <span className="text-xs bg-indigo-100 text-indigo-700 px-2 py-0.5 rounded-full font-medium mt-1 inline-block capitalize">
                {user?.role || "employee"}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
