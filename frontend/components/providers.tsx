"use client";

import React, { createContext, useContext, useEffect, useState } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MotionConfig } from "framer-motion";
import { getSupabaseBrowserClient, isSupabaseConfigured } from "@/lib/supabase";

type Theme = "light" | "dark";

interface ThemeContextValue {
  theme: Theme;
  toggleTheme: () => void;
  setTheme: (t: Theme) => void;
}

const ThemeContext = createContext<ThemeContextValue>({
  theme: "dark",
  toggleTheme: () => {},
  setTheme: () => {},
});

export function useTheme() {
  return useContext(ThemeContext);
}

interface AuthSessionUser {
  id: string;
  email: string;
  fullName: string;
  isDevSession: boolean;
}

interface AuthContextValue {
  user: AuthSessionUser | null;
  loading: boolean;
  signOut: () => Promise<void>;
  setDevSession: (email: string, fullName: string) => void;
  refreshAuth: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue>({
  user: null,
  loading: true,
  signOut: async () => {},
  setDevSession: () => {},
  refreshAuth: async () => {},
});

export function useAuth() {
  return useContext(AuthContext);
}

export function AppProviders({ children }: { children: React.ReactNode }) {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            staleTime: 30_000,
            retry: 1,
          },
        },
      })
  );

  const [theme, setThemeState] = useState<Theme>("dark");
  const [user, setUser] = useState<AuthSessionUser | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const saved = window.localStorage.getItem("careerpilot_theme");
    const initial: Theme = saved === "light" || saved === "dark" ? saved : "dark";
    setThemeState(initial);
    document.documentElement.classList.toggle("dark", initial === "dark");
  }, []);

  const setTheme = (t: Theme) => {
    setThemeState(t);
    window.localStorage.setItem("careerpilot_theme", t);
    document.documentElement.classList.toggle("dark", t === "dark");
  };

  const toggleTheme = () => setTheme(theme === "dark" ? "light" : "dark");

  const refreshAuth = async () => {
    const supabase = getSupabaseBrowserClient();
    if (supabase && isSupabaseConfigured()) {
      const { data } = await supabase.auth.getUser();
      if (data.user) {
        setUser({
          id: data.user.id,
          email: data.user.email || "",
          fullName:
            (data.user.user_metadata?.full_name as string) ||
            data.user.email?.split("@")[0] ||
            "User",
          isDevSession: false,
        });
      } else {
        setUser(null);
      }
      setLoading(false);
      return;
    }

    const raw = window.localStorage.getItem("careerpilot_dev_session");
    if (raw) {
      try {
        const parsed = JSON.parse(raw) as AuthSessionUser;
        setUser(parsed);
      } catch {
        setUser(null);
      }
    } else {
      setUser(null);
    }
    setLoading(false);
  };

  useEffect(() => {
    refreshAuth();
    const supabase = getSupabaseBrowserClient();
    if (!supabase) return;
    const { data: sub } = supabase.auth.onAuthStateChange(() => {
      refreshAuth();
    });
    return () => {
      sub.subscription.unsubscribe();
    };
  }, []);

  const setDevSession = (email: string, fullName: string) => {
    const cleanEmail = email.trim().toLowerCase();
    const sessionUser: AuthSessionUser = {
      id: cleanEmail,
      email: cleanEmail,
      fullName: fullName.trim() || cleanEmail.split("@")[0] || "Developer",
      isDevSession: true,
    };
    window.localStorage.setItem("careerpilot_dev_session", JSON.stringify(sessionUser));
    setUser(sessionUser);
  };

  const signOut = async () => {
    const supabase = getSupabaseBrowserClient();
    if (supabase) {
      await supabase.auth.signOut();
    }
    window.localStorage.removeItem("careerpilot_dev_session");
    setUser(null);
    queryClient.clear();
  };

  return (
    <QueryClientProvider client={queryClient}>
      <ThemeContext.Provider value={{ theme, toggleTheme, setTheme }}>
        <AuthContext.Provider value={{ user, loading, signOut, setDevSession, refreshAuth }}>
          <MotionConfig reducedMotion="user">{children}</MotionConfig>
        </AuthContext.Provider>
      </ThemeContext.Provider>
    </QueryClientProvider>
  );
}
