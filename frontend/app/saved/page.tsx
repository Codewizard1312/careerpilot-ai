"use client";

import React from "react";
import Link from "next/link";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Bookmark, KanbanSquare, Trash2 } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { Badge, Button, Card, EmptyState, ErrorBanner, SkeletonList } from "@/components/ui/primitives";
import { apiFetch } from "@/lib/api-client";
import { formatSalary } from "@/lib/utils";
import type { SavedJobItem } from "@/types/api";

export default function SavedJobsPage() {
  const qc = useQueryClient();
  const savedQ = useQuery({
    queryKey: ["saved-jobs"],
    queryFn: () => apiFetch<SavedJobItem[]>("/saved-jobs"),
  });

  const handleRemove = async (id: string) => {
    await apiFetch(`/saved-jobs/${id}`, { method: "DELETE" });
    qc.invalidateQueries({ queryKey: ["saved-jobs"] });
  };

  const handleMoveToTracker = async (jobId: string) => {
    await apiFetch("/applications", {
      method: "POST",
      body: JSON.stringify({ job_id: jobId, status: "saved" }),
    });
    qc.invalidateQueries({ queryKey: ["applications"] });
  };

  return (
    <AppShell title="Saved Jobs" subtitle="Bookmarked opportunities ready for application tracking.">
      {savedQ.error ? (
        <ErrorBanner message="Failed to load saved jobs." onRetry={() => savedQ.refetch()} />
      ) : savedQ.isLoading ? (
        <SkeletonList count={3} />
      ) : savedQ.data?.length ? (
        <div className="grid gap-4 md:grid-cols-2">
          {savedQ.data.map((item) => (
            <Card key={item.id} className="space-y-3">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <Link href={`/jobs/${item.job.id}`} className="text-base font-semibold hover:text-[var(--accent)]">
                    {item.job.title}
                  </Link>
                  <p className="text-xs text-[var(--text-secondary)]">
                    {item.job.company_name} · {item.job.location}
                  </p>
                </div>
                <Badge tone="accent">{item.job.work_mode}</Badge>
              </div>
              <p className="text-xs font-medium">
                {formatSalary(
                  item.job.min_salary,
                  item.job.max_salary,
                  item.job.salary_currency,
                  item.job.salary_period
                )}
              </p>
              {item.notes ? <p className="text-xs text-[var(--text-muted)]">Note: {item.notes}</p> : null}
              <div className="flex items-center justify-between border-t border-[var(--border-subtle)] pt-3">
                <Button size="sm" variant="secondary" onClick={() => handleMoveToTracker(item.job.id)}>
                  <KanbanSquare className="h-3.5 w-3.5" /> Add to Tracker
                </Button>
                <Button size="sm" variant="ghost" onClick={() => handleRemove(item.id)}>
                  <Trash2 className="h-3.5 w-3.5" /> Remove
                </Button>
              </div>
            </Card>
          ))}
        </div>
      ) : (
        <EmptyState
          icon={<Bookmark className="h-5 w-5" />}
          title="No saved jobs yet"
          description="Save roles from Job Discovery or ask the AI Career Agent to save a position for you."
          action={<Link href="/jobs"><Button size="sm">Browse Jobs</Button></Link>}
        />
      )}
    </AppShell>
  );
}
