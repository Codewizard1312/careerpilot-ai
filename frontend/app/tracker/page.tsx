"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { KanbanSquare } from "lucide-react";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { AppShell } from "@/components/app-shell";
import { Badge, Card, EmptyState, ErrorBanner, Input, Select, SkeletonList } from "@/components/ui/primitives";
import { apiFetch } from "@/lib/api-client";
import type { ApplicationItem, ApplicationsResponse, ApplicationStatus } from "@/types/api";

const COLUMNS: Array<{ key: ApplicationStatus; label: string }> = [
  { key: "saved", label: "Saved" },
  { key: "applied", label: "Applied" },
  { key: "assessment", label: "Assessment" },
  { key: "interview", label: "Interview" },
  { key: "offer", label: "Offer" },
  { key: "rejected", label: "Rejected" },
  { key: "withdrawn", label: "Withdrawn" },
];

export default function TrackerPage() {
  const qc = useQueryClient();
  const [search, setSearch] = useState("");
  const [draggedId, setDraggedId] = useState<string | null>(null);
  const [editingNotes, setEditingNotes] = useState<Record<string, string>>({});

  const appsQ = useQuery({
    queryKey: ["applications", search],
    queryFn: () =>
      apiFetch<ApplicationsResponse>(
        `/applications${search ? `?q=${encodeURIComponent(search)}` : ""}`
      ),
  });

  const updateStatus = async (appId: string, status: ApplicationStatus) => {
    await apiFetch<ApplicationItem>(`/applications/${appId}`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    });
    qc.invalidateQueries({ queryKey: ["applications"] });
  };

  const saveNotes = async (appId: string, notes: string) => {
    await apiFetch<ApplicationItem>(`/applications/${appId}`, {
      method: "PATCH",
      body: JSON.stringify({ notes }),
    });
    qc.invalidateQueries({ queryKey: ["applications"] });
  };

  const items = appsQ.data?.items || [];
  const chartData = COLUMNS.map((c) => ({
    name: c.label,
    count: appsQ.data?.counts_by_status?.[c.key] ?? 0,
  }));

  return (
    <AppShell
      title="Application Tracker"
      subtitle="Drag cards across stages or use status controls to track applications and interview history."
    >
      <div className="mb-6 grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-1">
          <label className="mb-1.5 block text-xs font-medium">Search Tracked Applications</label>
          <Input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter by role, company, or notes..."
          />
          <p className="mt-3 text-xs text-[var(--text-secondary)]">
            Total tracked: <strong>{appsQ.data?.total ?? 0}</strong> (manual tracking only; CareerPilot never
            auto-submits external applications).
          </p>
        </Card>
        <Card className="lg:col-span-2">
          <h2 className="mb-2 text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
            Progress Breakdown
          </h2>
          <div className="h-32 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 10 }} width={24} />
                <Tooltip />
                <Bar dataKey="count" fill="#6366f1" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      {appsQ.error ? (
        <ErrorBanner message="Failed to load applications." onRetry={() => appsQ.refetch()} />
      ) : appsQ.isLoading ? (
        <SkeletonList count={3} />
      ) : items.length === 0 && !search ? (
        <EmptyState
          icon={<KanbanSquare className="h-5 w-5" />}
          title="No applications tracked yet"
          description="Add any opportunity from Job Discovery or Saved Jobs to start tracking your pipeline."
        />
      ) : (
        <div className="grid gap-4 overflow-x-auto pb-4 md:grid-cols-3 xl:grid-cols-7">
          {COLUMNS.map((col) => {
            const colItems = items.filter((i) => i.status === col.key);
            return (
              <div
                key={col.key}
                onDragOver={(e) => e.preventDefault()}
                onDrop={() => {
                  if (draggedId) {
                    updateStatus(draggedId, col.key);
                    setDraggedId(null);
                  }
                }}
                className="min-h-[260px] rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-3"
              >
                <div className="mb-3 flex items-center justify-between">
                  <span className="text-xs font-semibold">{col.label}</span>
                  <Badge>{colItems.length}</Badge>
                </div>
                <div className="space-y-2.5">
                  {colItems.map((app) => (
                    <div
                      key={app.id}
                      draggable
                      onDragStart={() => setDraggedId(app.id)}
                      className="cursor-grab rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-subtle)] p-3 text-xs space-y-2"
                    >
                      <div>
                        <Link
                          href={`/jobs/${app.job_id}`}
                          className="font-semibold text-[var(--text-primary)] hover:text-[var(--accent)]"
                        >
                          {app.job.title}
                        </Link>
                        <p className="text-[11px] text-[var(--text-secondary)]">{app.job.company_name}</p>
                      </div>

                      <Select
                        className="h-7 w-full text-[11px]"
                        value={app.status}
                        onChange={(e) => updateStatus(app.id, e.target.value as ApplicationStatus)}
                        aria-label={`Change status for ${app.job.title}`}
                      >
                        {COLUMNS.map((opt) => (
                          <option key={opt.key} value={opt.key}>
                            {opt.label}
                          </option>
                        ))}
                      </Select>

                      <textarea
                        rows={2}
                        value={editingNotes[app.id] ?? app.notes}
                        onChange={(e) =>
                          setEditingNotes((prev) => ({ ...prev, [app.id]: e.target.value }))
                        }
                        onBlur={(e) => saveNotes(app.id, e.target.value)}
                        placeholder="Add notes..."
                        className="w-full rounded border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-1.5 text-[11px]"
                      />

                      {app.history.length > 0 ? (
                        <p className="text-[10px] text-[var(--text-muted)]">
                          Last update: {app.history[app.history.length - 1]?.to_status} (
                          {new Date(app.updated_at).toLocaleDateString()})
                        </p>
                      ) : null}
                    </div>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </AppShell>
  );
}
