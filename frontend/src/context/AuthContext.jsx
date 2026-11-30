import React, { createContext, useContext, useState, useCallback, useEffect } from "react";
import api from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const stored = localStorage.getItem("autoflow_user");
      return stored ? JSON.parse(stored) : null;
    } catch {
      return null;
    }
  });
  const [authLoading, setAuthLoading] = useState(false);

  // Sync user profile from MongoDB when a valid JWT token exists
  useEffect(() => {
    const token = localStorage.getItem("autoflow_token");
    if (!token || token === "demo_token") {
      if (token === "demo_token") {
        localStorage.removeItem("autoflow_token");
        localStorage.removeItem("autoflow_user");
        setUser(null);
      }
      return;
    }
    let mounted = true;
    setAuthLoading(true);
    api
      .get("/auth/me")
      .then(({ data }) => {
        if (mounted) {
          localStorage.setItem("autoflow_user", JSON.stringify(data));
          setUser(data);
        }
      })
      .catch(() => {
        // 401 interceptor handles cleanup
      })
      .finally(() => {
        if (mounted) setAuthLoading(false);
      });
    return () => {
      mounted = false;
    };
  }, []);

  const login = useCallback(async (email, password) => {
    const { data } = await api.post("/auth/login", { email, password });
    localStorage.setItem("autoflow_token", data.access_token);
    localStorage.setItem("autoflow_user", JSON.stringify(data.user));
    setUser(data.user);
    return data.user;
  }, []);

  const register = useCallback(async (payload) => {
    const { data } = await api.post("/auth/register", payload);
    localStorage.setItem("autoflow_token", data.access_token);
    localStorage.setItem("autoflow_user", JSON.stringify(data.user));
    setUser(data.user);
    return data.user;
  }, []);

  const updateUser = useCallback((updatedUser) => {
    localStorage.setItem("autoflow_user", JSON.stringify(updatedUser));
    setUser(updatedUser);
  }, []);

  const logout = useCallback(() => {
    localStorage.removeItem("autoflow_token");
    localStorage.removeItem("autoflow_user");
    setUser(null);
  }, []);

  return (
    <AuthContext.Provider value={{ user, authLoading, login, register, updateUser, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
