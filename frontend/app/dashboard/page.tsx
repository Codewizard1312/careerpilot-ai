"use client";

import React from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, Bookmark, Bot, FileText, KanbanSquare, Sparkles } from "lucide-react";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { AppShell } from "@/components/app-shell";
import { Badge, Button, Card, ErrorBanner, SkeletonList } from "@/components/ui/primitives";
import { apiFetch } from "@/lib/api-client";
import type {
  ApplicationsResponse,
  ConversationSummary,
  Preferences,
  RecommendationsResponse,
  SavedJobItem,
} from "@/types/api";

export default function DashboardPage() {
  const prefQ = useQuery({
    queryKey: ["preferences"],
    queryFn: () => apiFetch<Preferences>("/preferences"),
  });
  const recQ = useQuery({
    queryKey: ["recommendations", 4],
    queryFn: () => apiFetch<RecommendationsResponse>("/recommendations?limit=4"),
  });
  const appsQ = useQuery({
    queryKey: ["applications"],
    queryFn: () => apiFetch<ApplicationsResponse>("/applications"),
  });
  const savedQ = useQuery({
    queryKey: ["saved-jobs"],
    queryFn: () => apiFetch<SavedJobItem[]>("/saved-jobs"),
  });
  const convQ = useQuery({
    queryKey: ["conversations"],
    queryFn: () => apiFetch<ConversationSummary[]>("/conversations"),
  });

  const chartData = Object.entries(appsQ.data?.counts_by_status || {}).map(([name, count]) => ({
    name,
    count,
  }));

  return (
    <AppShell
      title="Career Workspace"
      subtitle="Overview of your personalised matches, application funnel, and active AI sessions."
    >
      {prefQ.error ? <ErrorBanner message="Unable to load profile preferences." onRetry={() => prefQ.refetch()} /> : null}

      {prefQ.data && !prefQ.data.onboarding_completed ? (
        <Card className="mb-6 flex flex-wrap items-center justify-between gap-4 border-[var(--accent)]/40 bg-[var(--accent-soft)]">
          <div>
            <h2 className="text-sm font-semibold">Complete your career onboarding</h2>
            <p className="text-xs text-[var(--text-secondary)]">
              Add your skills, role targets, and work-mode preferences to unlock tailored recommendations.
            </p>
          </div>
          <Link href="/onboarding">
            <Button size="sm">Complete Onboarding <ArrowRight className="h-3.5 w-3.5" /></Button>
          </Link>
        </Card>
      ) : null}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <p className="text-xs text-[var(--text-secondary)]">Profile Skills</p>
          <p className="mt-1 text-2xl font-semibold">{prefQ.data?.skills.length ?? 0}</p>
          <Link href="/profile" className="mt-2 inline-block text-xs text-[var(--accent)] hover:underline">
            Edit skills →
          </Link>
        </Card>
        <Card>
          <p className="text-xs text-[var(--text-secondary)]">Saved Opportunities</p>
          <p className="mt-1 text-2xl font-semibold">{savedQ.data?.length ?? 0}</p>
          <Link href="/saved" className="mt-2 inline-block text-xs text-[var(--accent)] hover:underline">
            View saved →
          </Link>
        </Card>
        <Card>
          <p className="text-xs text-[var(--text-secondary)]">Tracked Applications</p>
          <p className="mt-1 text-2xl font-semibold">{appsQ.data?.total ?? 0}</p>
          <Link href="/tracker" className="mt-2 inline-block text-xs text-[var(--accent)] hover:underline">
            Open Kanban →
          </Link>
        </Card>
        <Card>
          <p className="text-xs text-[var(--text-secondary)]">Agent Conversations</p>
          <p className="mt-1 text-2xl font-semibold">{convQ.data?.length ?? 0}</p>
          <Link href="/agent" className="mt-2 inline-block text-xs text-[var(--accent)] hover:underline">
            Launch agent →
          </Link>
        </Card>
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <div className="mb-4 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-[var(--accent)]" />
              <h2 className="text-sm font-semibold">Top Recommended Roles</h2>
            </div>
            <Link href="/recommendations" className="text-xs text-[var(--accent)] hover:underline">
              See all
            </Link>
          </div>
          {recQ.isLoading ? (
            <SkeletonList count={3} />
          ) : recQ.data?.items.length ? (
            <div className="space-y-3">
              {recQ.data.items.map((rec) => (
                <div
                  key={rec.job.id}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-subtle)] p-3.5"
                >
                  <div>
                    <Link href={`/jobs/${rec.job.id}`} className="text-sm font-semibold hover:text-[var(--accent)]">
                      {rec.job.title}
                    </Link>
                    <p className="text-xs text-[var(--text-secondary)]">
                      {rec.job.company_name} · {rec.job.location} ({rec.job.work_mode})
                    </p>
                    <p className="mt-1 text-[11px] text-[var(--text-muted)]">{rec.explanation}</p>
                  </div>
                  <Badge tone="accent">{rec.compatibility_score}% heuristic fit</Badge>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-[var(--text-secondary)]">No recommendations available yet.</p>
          )}
        </Card>

        <div className="space-y-6">
          <Card>
            <h2 className="mb-3 text-sm font-semibold">Application Pipeline</h2>
            <div className="h-44 w-full">
              {chartData.length > 0 ? (
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData}>
                    <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 10 }} width={24} />
                    <Tooltip />
                    <Bar dataKey="count" fill="#6366f1" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              ) : (
                <p className="text-xs text-[var(--text-secondary)]">Start tracking applications to populate pipeline metrics.</p>
              )}
            </div>
          </Card>

          <Card>
            <h2 className="mb-3 text-sm font-semibold">Quick Actions</h2>
            <div className="grid gap-2">
              <Link href="/agent"><Button variant="secondary" size="sm" className="w-full justify-start"><Bot className="h-4 w-4" /> Ask AI Career Agent</Button></Link>
              <Link href="/resume"><Button variant="secondary" size="sm" className="w-full justify-start"><FileText className="h-4 w-4" /> Upload & Analyse Resume</Button></Link>
              <Link href="/saved"><Button variant="secondary" size="sm" className="w-full justify-start"><Bookmark className="h-4 w-4" /> Review Saved Jobs</Button></Link>
              <Link href="/tracker"><Button variant="secondary" size="sm" className="w-full justify-start"><KanbanSquare className="h-4 w-4" /> Manage Application Board</Button></Link>
            </div>
          </Card>
        </div>
      </div>
    </AppShell>
  );
}
