import { useState, useEffect, useCallback } from "react";
import { loadTokens, saveTokens, getTokens, configureClient } from "../api/client";
import { authApi } from "../api/endpoints";
import type { User } from "../types/auth";

export function useAuth() {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    initialize();
  }, []);

  async function initialize() {
    setLoading(true);
    await loadTokens();
    const t = getTokens();
    if (t?.access_token) {
      try {
        const me = await authApi.me();
        setUser(me);
      } catch {
        await saveTokens(null);
      }
    }
    setLoading(false);
  }

  const login = useCallback(async (usernameOrEmail: string, password: string) => {
    setError(null);
    setLoading(true);
    try {
      const res = await authApi.login({ username_or_email: usernameOrEmail, password });
      await saveTokens({ access_token: res.access_token, refresh_token: res.refresh_token });
      setUser(res.user);
      return true;
    } catch (e: any) {
      setError(e.message || "Login failed");
      return false;
    } finally {
      setLoading(false);
    }
  }, []);

  const register = useCallback(async (username: string, email: string, password: string) => {
    setError(null);
    setLoading(true);
    try {
      const res = await authApi.register({ username, email, password });
      await saveTokens({ access_token: res.access_token, refresh_token: res.refresh_token });
      setUser(res.user);
      return true;
    } catch (e: any) {
      setError(e.message || "Registration failed");
      return false;
    } finally {
      setLoading(false);
    }
  }, []);

  const logout = useCallback(async () => {
    await saveTokens(null);
    setUser(null);
  }, []);

  return { user, loading, error, login, register, logout, setServerUrl: configureClient };
}
