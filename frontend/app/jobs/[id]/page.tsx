"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, Bookmark, ExternalLink, KanbanSquare } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { useAuth } from "@/components/providers";
import { Badge, Button, Card, ErrorBanner, SkeletonList } from "@/components/ui/primitives";
import { apiFetch } from "@/lib/api-client";
import { formatSalary } from "@/lib/utils";
import type { JobDetail } from "@/types/api";

export default function JobDetailPage() {
  const params = useParams<{ id: string }>();
  const { user } = useAuth();
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const jobQ = useQuery({
    queryKey: ["job-detail", params.id],
    queryFn: () => apiFetch<JobDetail>(`/jobs/${params.id}`),
    enabled: Boolean(params.id),
  });

  const handleSave = async () => {
    if (!user || !jobQ.data) {
      setStatusMsg("Sign in to save jobs.");
      return;
    }
    await apiFetch("/saved-jobs", {
      method: "POST",
      body: JSON.stringify({ job_id: jobQ.data.id }),
    });
    setStatusMsg("Saved to your workspace.");
  };

  const handleTrack = async () => {
    if (!user || !jobQ.data) {
      setStatusMsg("Sign in to track applications.");
      return;
    }
    await apiFetch("/applications", {
      method: "POST",
      body: JSON.stringify({ job_id: jobQ.data.id, status: "applied" }),
    });
    setStatusMsg("Added to Application Tracker (status: applied).");
  };

  return (
    <AppShell title={jobQ.data?.title || "Job Details"} requireAuth={false}>
      <div className="mb-4">
        <Link href="/jobs" className="inline-flex items-center gap-1.5 text-xs text-[var(--accent)] hover:underline">
          <ArrowLeft className="h-3.5 w-3.5" /> Back to Job Discovery
        </Link>
      </div>

      {jobQ.error ? (
        <ErrorBanner message="Unable to load job details." onRetry={() => jobQ.refetch()} />
      ) : jobQ.isLoading || !jobQ.data ? (
        <SkeletonList count={2} />
      ) : (
        <div className="grid gap-6 lg:grid-cols-3">
          <Card className="space-y-5 lg:col-span-2">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h2 className="text-xl font-semibold">{jobQ.data.title}</h2>
                <p className="mt-1 text-sm text-[var(--text-secondary)]">
                  {jobQ.data.company_name} · {jobQ.data.company_industry} ({jobQ.data.company_size})
                </p>
              </div>
              <div className="flex gap-1.5">
                {jobQ.data.is_synthetic ? <Badge tone="warning">Synthetic Demo</Badge> : null}
                <Badge tone="accent">{jobQ.data.work_mode}</Badge>
                <Badge>{jobQ.data.employment_type.replace("_", " ")}</Badge>
              </div>
            </div>

            <div className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-subtle)] p-4 text-sm leading-relaxed">
              {jobQ.data.description}
            </div>

            <div>
              <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                Required Skills
              </h3>
              <div className="flex flex-wrap gap-1.5">
                {jobQ.data.required_skills.map((s) => (
                  <Badge key={s} tone="accent">{s}</Badge>
                ))}
              </div>
            </div>

            {jobQ.data.preferred_skills.length > 0 ? (
              <div>
                <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                  Preferred Skills
                </h3>
                <div className="flex flex-wrap gap-1.5">
                  {jobQ.data.preferred_skills.map((s) => (
                    <Badge key={s}>{s}</Badge>
                  ))}
                </div>
              </div>
            ) : null}
          </Card>

          <Card className="h-fit space-y-4">
            <h3 className="text-sm font-semibold">Opportunity Metadata</h3>
            <dl className="space-y-2 text-xs">
              <div className="flex justify-between">
                <dt className="text-[var(--text-muted)]">Location</dt>
                <dd>{jobQ.data.location}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-[var(--text-muted)]">Compensation</dt>
                <dd className="font-medium">
                  {formatSalary(
                    jobQ.data.min_salary,
                    jobQ.data.max_salary,
                    jobQ.data.salary_currency,
                    jobQ.data.salary_period
                  )}
                </dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-[var(--text-muted)]">Experience</dt>
                <dd>{jobQ.data.min_experience_years}+ yrs</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-[var(--text-muted)]">Source</dt>
                <dd>{jobQ.data.source}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-[var(--text-muted)]">Last Verified</dt>
                <dd>{new Date(jobQ.data.last_verified_at).toLocaleDateString()}</dd>
              </div>
            </dl>

            {statusMsg ? (
              <p className="rounded-lg bg-[var(--accent-soft)] p-2.5 text-xs text-[var(--accent)]">
                {statusMsg}
              </p>
            ) : null}

            <div className="space-y-2 pt-2">
              <a
                href={jobQ.data.application_url}
                target="_blank"
                rel="noopener noreferrer"
                className="block"
              >
                <Button className="w-full">
                  Apply Externally <ExternalLink className="h-3.5 w-3.5" />
                </Button>
              </a>
              <Button variant="secondary" className="w-full" onClick={handleSave}>
                <Bookmark className="h-3.5 w-3.5" /> Save Job
              </Button>
              <Button variant="secondary" className="w-full" onClick={handleTrack}>
                <KanbanSquare className="h-3.5 w-3.5" /> Track as Applied
              </Button>
              <Link href={`/skills?jobId=${jobQ.data.id}`} className="block">
                <Button variant="ghost" className="w-full">Check Skill Gap →</Button>
              </Link>
            </div>
          </Card>
        </div>
      )}
    </AppShell>
  );
}
