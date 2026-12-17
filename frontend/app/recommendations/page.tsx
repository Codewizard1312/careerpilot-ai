"use client";

import React from "react";
import Link from "next/link";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Bookmark, Sparkles, ThumbsDown, ThumbsUp } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { Badge, Button, Card, EmptyState, ErrorBanner, SkeletonList } from "@/components/ui/primitives";
import { apiFetch } from "@/lib/api-client";
import { formatSalary } from "@/lib/utils";
import type { RecommendationsResponse } from "@/types/api";

export default function RecommendationsPage() {
  const qc = useQueryClient();
  const recQ = useQuery({
    queryKey: ["recommendations", 20],
    queryFn: () => apiFetch<RecommendationsResponse>("/recommendations?limit=20"),
  });

  const sendFeedback = async (jobId: string, signal: "interested" | "not_interested" | "saved" | "applied") => {
    await apiFetch("/feedback", {
      method: "POST",
      body: JSON.stringify({ job_id: jobId, signal }),
    });
    if (signal === "saved") {
      await apiFetch("/saved-jobs", { method: "POST", body: JSON.stringify({ job_id: jobId }) });
      qc.invalidateQueries({ queryKey: ["saved-jobs"] });
    }
    if (signal === "applied") {
      await apiFetch("/applications", {
        method: "POST",
        body: JSON.stringify({ job_id: jobId, status: "applied" }),
      });
      qc.invalidateQueries({ queryKey: ["applications"] });
    }
    qc.invalidateQueries({ queryKey: ["recommendations"] });
  };

  return (
    <AppShell
      title="Personalised Recommendations"
      subtitle="Hybrid weighted ranking combining semantic similarity (35%), skills (30%), roles (15%), experience (10%), location/mode (5%), and freshness (5%)."
    >
      <div className="mb-4 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] px-4 py-3 text-xs text-[var(--text-secondary)]">
        Compatibility scores are transparent heuristic estimates derived from your profile and resume — not probabilities of receiving an offer.
      </div>

      {recQ.error ? (
        <ErrorBanner message="Unable to compute recommendations." onRetry={() => recQ.refetch()} />
      ) : recQ.isLoading ? (
        <SkeletonList count={4} />
      ) : recQ.data?.items.length ? (
        <div className="space-y-4">
          {recQ.data.items.map((item) => (
            <Card key={item.job.id} className="space-y-3">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <Link href={`/jobs/${item.job.id}`} className="text-base font-semibold hover:text-[var(--accent)]">
                    {item.job.title}
                  </Link>
                  <p className="text-xs text-[var(--text-secondary)]">
                    {item.job.company_name} · {item.job.location} ({item.job.work_mode}) ·{" "}
                    {formatSalary(
                      item.job.min_salary,
                      item.job.max_salary,
                      item.job.salary_currency,
                      item.job.salary_period
                    )}
                  </p>
                </div>
                <Badge tone="accent" className="text-sm">
                  {item.compatibility_score}% heuristic fit
                </Badge>
              </div>

              <p className="text-xs text-[var(--text-secondary)]">{item.explanation}</p>

              <div className="grid gap-3 text-xs sm:grid-cols-2">
                <div>
                  <span className="font-medium text-emerald-500">Matched skills: </span>
                  <span className="text-[var(--text-secondary)]">
                    {item.matched_skills.join(", ") || "Add skills in Profile to compare"}
                  </span>
                </div>
                <div>
                  <span className="font-medium text-amber-500">Missing skills: </span>
                  <span className="text-[var(--text-secondary)]">
                    {item.missing_skills.join(", ") || "None"}
                  </span>
                </div>
              </div>

              {item.eligibility_concerns.length > 0 ? (
                <div className="rounded-lg bg-amber-500/10 px-3 py-2 text-xs text-amber-500">
                  Eligibility note: {item.eligibility_concerns.join(" ")}
                </div>
              ) : null}

              <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[var(--border-subtle)] pt-3">
                <div className="flex flex-wrap gap-2">
                  <Button size="sm" variant="secondary" onClick={() => sendFeedback(item.job.id, "interested")}>
                    <ThumbsUp className="h-3.5 w-3.5" /> Interested
                  </Button>
                  <Button size="sm" variant="ghost" onClick={() => sendFeedback(item.job.id, "not_interested")}>
                    <ThumbsDown className="h-3.5 w-3.5" /> Not Interested
                  </Button>
                  <Button size="sm" variant="ghost" onClick={() => sendFeedback(item.job.id, "saved")}>
                    <Bookmark className="h-3.5 w-3.5" /> Save
                  </Button>
                  <Button size="sm" variant="ghost" onClick={() => sendFeedback(item.job.id, "applied")}>
                    Mark Applied
                  </Button>
                </div>
                <Link href={`/skills?jobId=${item.job.id}`} className="text-xs text-[var(--accent)] hover:underline">
                  Skill Gap Roadmap →
                </Link>
              </div>
            </Card>
          ))}
        </div>
      ) : (
        <EmptyState
          icon={<Sparkles className="h-5 w-5" />}
          title="No eligible recommendations found"
          description="Complete your onboarding preferences or reset 'Not Interested' filters."
          action={<Link href="/onboarding"><Button size="sm">Update Preferences</Button></Link>}
        />
      )}
    </AppShell>
  );
}
