"use client";

import React, { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Target } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { Badge, Card, EmptyState, ErrorBanner, Select, SkeletonList } from "@/components/ui/primitives";
import { apiFetch } from "@/lib/api-client";
import type { JobDetail, JobSearchResponse, Preferences } from "@/types/api";

export default function SkillGapPage() {
  const [selectedJobId, setSelectedJobId] = useState("");

  const prefQ = useQuery({
    queryKey: ["preferences"],
    queryFn: () => apiFetch<Preferences>("/preferences"),
  });
  const jobsQ = useQuery({
    queryKey: ["jobs-for-skill-gap"],
    queryFn: () => apiFetch<JobSearchResponse>("/jobs?page=1&page_size=25"),
  });
  const jobDetailQ = useQuery({
    queryKey: ["job-detail", selectedJobId],
    queryFn: () => apiFetch<JobDetail>(`/jobs/${selectedJobId}`),
    enabled: Boolean(selectedJobId),
  });

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const jid = params.get("jobId");
    if (jid) setSelectedJobId(jid);
  }, []);

  useEffect(() => {
    if (!selectedJobId && jobsQ.data?.items[0]?.id) {
      setSelectedJobId(jobsQ.data.items[0].id);
    }
  }, [jobsQ.data, selectedJobId]);

  const userSkills = new Set((prefQ.data?.skills || []).map((s) => s.toLowerCase()));
  const targetJob = jobDetailQ.data;
  const allTargetSkills = targetJob
    ? Array.from(new Set([...targetJob.required_skills, ...targetJob.preferred_skills]))
    : [];
  const matched = allTargetSkills.filter((s) => userSkills.has(s.toLowerCase()));
  const missing = allTargetSkills.filter((s) => !userSkills.has(s.toLowerCase()));

  return (
    <AppShell
      title="Skill Gap Analysis"
      subtitle="Compare your profile skills against any target role and generate a focused learning roadmap."
    >
      <Card className="mb-6">
        <label className="mb-2 block text-xs font-medium">Select Target Opportunity</label>
        <Select
          className="w-full"
          value={selectedJobId}
          onChange={(e) => setSelectedJobId(e.target.value)}
        >
          {(jobsQ.data?.items || []).map((j) => (
            <option key={j.id} value={j.id}>
              {j.title} — {j.company_name} ({j.work_mode})
            </option>
          ))}
        </Select>
      </Card>

      {jobDetailQ.error ? (
        <ErrorBanner message="Unable to analyse skill gap for this role." />
      ) : jobDetailQ.isLoading ? (
        <SkeletonList count={2} />
      ) : targetJob ? (
        <div className="grid gap-6 md:grid-cols-2">
          <Card className="space-y-4">
            <h2 className="text-base font-semibold">Skill Overlap for {targetJob.title}</h2>
            <div>
              <h3 className="mb-2 text-xs font-semibold text-emerald-500">
                Matched Skills ({matched.length})
              </h3>
              <div className="flex flex-wrap gap-1.5">
                {matched.length ? (
                  matched.map((s) => <Badge key={s} tone="success">{s}</Badge>)
                ) : (
                  <p className="text-xs text-[var(--text-muted)]">No overlapping skills found yet.</p>
                )}
              </div>
            </div>
            <div>
              <h3 className="mb-2 text-xs font-semibold text-amber-500">
                Missing Skills ({missing.length})
              </h3>
              <div className="flex flex-wrap gap-1.5">
                {missing.length ? (
                  missing.map((s) => <Badge key={s} tone="warning">{s}</Badge>)
                ) : (
                  <p className="text-xs text-emerald-500">All listed role skills are present in your profile!</p>
                )}
              </div>
            </div>
          </Card>

          <Card className="space-y-3">
            <h2 className="text-base font-semibold">Recommended Learning Roadmap</h2>
            <ol className="list-decimal space-y-2 pl-4 text-xs leading-relaxed text-[var(--text-secondary)]">
              {missing.length > 0 ? (
                <>
                  <li>
                    <strong>Weeks 1–2 (Core Foundations):</strong> Learn {missing.slice(0, 2).join(" & ")} using
                    official documentation and build a small focused prototype.
                  </li>
                  <li>
                    <strong>Weeks 3–4 (Applied Integration):</strong> Integrate{" "}
                    {missing.slice(0, 3).join(", ")} into a measurable project with automated tests.
                  </li>
                  <li>
                    <strong>Week 5 (Role Readiness):</strong> Practice system design and domain questions tailored
                    to {targetJob.title} at {targetJob.company_name}.
                  </li>
                </>
              ) : (
                <li>
                  Your core skill checklist is covered. Focus on benchmarking project latency, writing
                  integration tests, and preparing walkthrough examples for {targetJob.company_name}.
                </li>
              )}
            </ol>
          </Card>
        </div>
      ) : (
        <EmptyState
          icon={<Target className="h-5 w-5" />}
          title="No target job selected"
          description="Pick an active role above to inspect matched skills and gaps."
        />
      )}
    </AppShell>
  );
}
