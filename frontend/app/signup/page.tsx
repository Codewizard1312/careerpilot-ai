"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "@/components/providers";
import { Button, Card, Input } from "@/components/ui/primitives";
import { getSupabaseBrowserClient, isSupabaseConfigured } from "@/lib/supabase";

export default function SignupPage() {
  const router = useRouter();
  const { setDevSession, refreshAuth } = useAuth();
  const [fullName, setFullName] = useState("");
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
        const { data, error: signErr } = await supabase.auth.signUp({
          email,
          password,
          options: { data: { full_name: fullName } },
        });
        if (signErr) throw signErr;
        if (data.session) {
          await refreshAuth();
          router.push("/onboarding");
        } else {
          setInfo("Check your email inbox to confirm your account, then sign in.");
        }
      } else {
        setDevSession(email, fullName || "Developer");
        router.push("/onboarding");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign up failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-[var(--bg-canvas)] px-4">
      <Card className="w-full max-w-md p-6">
        <Link href="/" className="text-xs font-semibold text-[var(--accent)]">
          ← Back to CareerPilot AI
        </Link>
        <h1 className="mt-3 text-xl font-semibold">Create your CareerPilot account</h1>
        <p className="mt-1 text-xs text-[var(--text-secondary)]">
          Personalise your role preferences, resume insights, and conversational memory.
        </p>

        <form onSubmit={handleSubmit} className="mt-5 space-y-4">
          <div>
            <label className="mb-1 block text-xs font-medium">Full Name</label>
            <Input
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="Ayush Bhushan"
            />
          </div>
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
                minLength={6}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Minimum 6 characters"
              />
            </div>
          ) : null}

          {error ? <p className="text-xs text-red-500">{error}</p> : null}
          {info ? <p className="text-xs text-emerald-500">{info}</p> : null}

          <Button type="submit" className="w-full" disabled={loading}>
            {loading ? "Creating account..." : "Create Account"}
          </Button>
        </form>

        <p className="mt-5 text-center text-xs text-[var(--text-secondary)]">
          Already have an account?{" "}
          <Link href="/login" className="font-medium text-[var(--accent)] hover:underline">
            Sign in
          </Link>
        </p>
      </Card>
    </div>
  );
}
