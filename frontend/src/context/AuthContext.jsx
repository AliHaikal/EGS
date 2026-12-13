import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { authApi } from "../api/authApi";
import {
  clearAuthStorage,
  getStoredTokens,
  setStoredTokens,
  USER_STORAGE_KEY,
} from "../api/client";

const AuthContext = createContext(null);

export const ROLE_HOME = {
  ADMIN: "/admin/dashboard",
  ORGANIZER: "/organizer/dashboard",
  PLAYER: "/player/dashboard",
  VIEWER: "/",
};

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const raw = localStorage.getItem(USER_STORAGE_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  });
  const [loading, setLoading] = useState(() => Boolean(getStoredTokens()?.access));

  const syncUser = useCallback(async () => {
    const tokens = getStoredTokens();
    if (!tokens?.access) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const data = await authApi.me();
      setUser(data.user);
      localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(data.user));
    } catch {
      clearAuthStorage();
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    syncUser();
    const onExpired = () => {
      clearAuthStorage();
      setUser(null);
    };
    window.addEventListener("egs:auth-expired", onExpired);
    return () => window.removeEventListener("egs:auth-expired", onExpired);
  }, [syncUser]);

  const login = async (identifier, password) => {
    const data = await authApi.login({ identifier, password });
    setStoredTokens({ access: data.access, refresh: data.refresh });
    localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(data.user));
    setUser(data.user);
    return data;
  };

  const register = async (payload) => authApi.register(payload);

  const logout = async () => {
    const tokens = getStoredTokens();
    try {
      if (tokens?.refresh) {
        await authApi.logout(tokens.refresh);
      }
    } catch {
      // Clear local session even if token was already expired
    } finally {
      clearAuthStorage();
      setUser(null);
    }
  };

  const value = {
    user,
    loading,
    isAuthenticated: Boolean(user),
    login,
    register,
    logout,
    refreshUser: syncUser,
    dashboardRoute: ROLE_HOME[user?.role] || "/",
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}
