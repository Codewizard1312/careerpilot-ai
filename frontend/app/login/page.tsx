"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "@/components/providers";
import { Button, Card, Input } from "@/components/ui/primitives";
import { getSupabaseBrowserClient, isSupabaseConfigured } from "@/lib/supabase";

export default function LoginPage() {
  const router = useRouter();
  const { setDevSession, refreshAuth } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const supabaseConfigured = isSupabaseConfigured();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setInfo(null);
    setLoading(true);
    try {
      const supabase = getSupabaseBrowserClient();
      if (supabase && supabaseConfigured) {
        const { error: authErr } = await supabase.auth.signInWithPassword({ email, password });
        if (authErr) throw authErr;
        await refreshAuth();
        router.push("/dashboard");
      } else {
        if (!email.trim()) throw new Error("Enter your email address for the local workspace.");
        setDevSession(email, email.split("@")[0] || "Developer");
        router.push("/dashboard");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign in failed");
    } finally {
      setLoading(false);
    }
  };

  const handleGoogleOAuth = async () => {
    const supabase = getSupabaseBrowserClient();
    if (!supabase || !supabaseConfigured) {
      setError("Google OAuth requires configured Supabase credentials.");
      return;
    }
    await supabase.auth.signInWithOAuth({
      provider: "google",
      options: { redirectTo: `${window.location.origin}/dashboard` },
    });
  };

  const handlePasswordReset = async () => {
    const supabase = getSupabaseBrowserClient();
    if (!supabase || !supabaseConfigured) {
      setInfo("Password reset emails are available when Supabase Auth is configured.");
      return;
    }
    if (!email) {
      setError("Enter your email address first to send a password reset link.");
      return;
    }
    const { error: resetErr } = await supabase.auth.resetPasswordForEmail(email, {
      redirectTo: `${window.location.origin}/settings`,
    });
    if (resetErr) setError(resetErr.message);
    else setInfo("Password reset email sent if an account exists for that address.");
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-[var(--bg-canvas)] px-4">
      <Card className="w-full max-w-md p-6">
        <Link href="/" className="text-xs font-semibold text-[var(--accent)]">
          ← Back to CareerPilot AI
        </Link>
        <h1 className="mt-3 text-xl font-semibold">Sign in to CareerPilot AI</h1>
        <p className="mt-1 text-xs text-[var(--text-secondary)]">
          {supabaseConfigured
            ? "Authenticate securely via Supabase Auth."
            : "Local development mode active (Supabase env vars not set). Enter an email to open an isolated local workspace."}
        </p>

        <form onSubmit={handleSubmit} className="mt-5 space-y-4">
          <div>
            <label className="mb-1 block text-xs font-medium">Email</label>
            <Input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
            />
          </div>
          {supabaseConfigured ? (
            <div>
              <label className="mb-1 block text-xs font-medium">Password</label>
              <Input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
              />
            </div>
          ) : null}

          {error ? <p className="text-xs text-red-500">{error}</p> : null}
          {info ? <p className="text-xs text-emerald-500">{info}</p> : null}

          <Button type="submit" className="w-full" disabled={loading}>
            {loading ? "Signing in..." : "Sign In"}
          </Button>
        </form>

        {supabaseConfigured ? (
          <div className="mt-3 space-y-2">
            <Button type="button" variant="secondary" className="w-full" onClick={handleGoogleOAuth}>
              Continue with Google
            </Button>
            <button
              type="button"
              onClick={handlePasswordReset}
              className="block w-full text-center text-xs text-[var(--text-secondary)] hover:underline cursor-pointer"
            >
              Forgot password?
            </button>
          </div>
        ) : null}

        <p className="mt-5 text-center text-xs text-[var(--text-secondary)]">
          New to CareerPilot AI?{" "}
          <Link href="/signup" className="font-medium text-[var(--accent)] hover:underline">
            Create an account
          </Link>
        </p>
      </Card>
    </div>
  );
}
