"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { Download, Moon, Sun, Trash2 } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { useAuth, useTheme } from "@/components/providers";
import { Button, Card } from "@/components/ui/primitives";
import { apiFetch } from "@/lib/api-client";

export default function SettingsPage() {
  const router = useRouter();
  const { theme, toggleTheme } = useTheme();
  const { signOut } = useAuth();
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const handleExport = async () => {
    const data = await apiFetch<Record<string, unknown>>("/account/export");
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `careerpilot-export-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(url);
    setStatusMsg("Account data exported as JSON.");
  };

  const handleDeleteAccount = async () => {
    await apiFetch("/account", { method: "DELETE" });
    await signOut();
    router.push("/");
  };

  return (
    <AppShell
      title="Settings & Privacy Controls"
      subtitle="Manage appearance, export your stored records, or permanently delete your account."
    >
      <div className="mx-auto max-w-2xl space-y-6">
        <Card className="flex items-center justify-between">
          <div>
            <h2 className="text-sm font-semibold">Theme Appearance</h2>
            <p className="text-xs text-[var(--text-secondary)]">
              Switch between near-black dark mode and warm off-white light mode.
            </p>
          </div>
          <Button variant="secondary" size="sm" onClick={toggleTheme}>
            {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            {theme === "dark" ? "Light Mode" : "Dark Mode"}
          </Button>
        </Card>

        <Card className="flex items-center justify-between gap-4">
          <div>
            <h2 className="text-sm font-semibold">Export Personal Data</h2>
            <p className="text-xs text-[var(--text-secondary)]">
              Download a JSON archive of your profile, skills, resumes, saved jobs, applications, and conversations.
            </p>
          </div>
          <Button variant="secondary" size="sm" onClick={handleExport}>
            <Download className="h-4 w-4" /> Export JSON
          </Button>
        </Card>

        <Card className="space-y-3 border-red-500/30">
          <h2 className="text-sm font-semibold text-red-500">Danger Zone — Delete Account</h2>
          <p className="text-xs text-[var(--text-secondary)]">
            Permanently deletes your profile, preferences, uploaded resumes, conversations, and application records.
          </p>
          {!confirmDelete ? (
            <Button variant="danger" size="sm" onClick={() => setConfirmDelete(true)}>
              <Trash2 className="h-4 w-4" /> Delete My Account
            </Button>
          ) : (
            <div className="flex flex-wrap items-center gap-2">
              <Button variant="danger" size="sm" onClick={handleDeleteAccount}>
                Confirm Permanent Deletion
              </Button>
              <Button variant="ghost" size="sm" onClick={() => setConfirmDelete(false)}>
                Cancel
              </Button>
            </div>
          )}
        </Card>

        {statusMsg ? <p className="text-xs text-emerald-500">{statusMsg}</p> : null}
      </div>
    </AppShell>
  );
}
