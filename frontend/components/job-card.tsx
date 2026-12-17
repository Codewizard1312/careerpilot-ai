"use client";

import React from "react";
import Link from "next/link";
import { Bookmark, Briefcase, ExternalLink, MapPin, Sparkles } from "lucide-react";
import { Badge, Button, Card } from "@/components/ui/primitives";
import { formatSalary } from "@/lib/utils";
import type { JobSummary } from "@/types/api";

export function JobCard({
  job,
  onSave,
  onTrack,
  saving,
}: {
  job: JobSummary;
  onSave?: (jobId: string) => void;
  onTrack?: (jobId: string) => void;
  saving?: boolean;
}) {
  return (
    <Card className="flex flex-col justify-between gap-4 transition-colors hover:border-[var(--border-strong)]">
      <div>
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div>
            <Link
              href={`/jobs/${job.id}`}
              className="text-base font-semibold text-[var(--text-primary)] hover:text-[var(--accent)]"
            >
              {job.title}
            </Link>
            <p className="mt-0.5 text-sm text-[var(--text-secondary)]">
              {job.company_name} · {job.company_industry}
            </p>
          </div>
          <div className="flex items-center gap-1.5">
            {job.is_synthetic ? <Badge tone="warning">Demo Listing</Badge> : null}
            <Badge tone="accent">{job.work_mode}</Badge>
            <Badge>{job.employment_type.replace("_", " ")}</Badge>
          </div>
        </div>

        <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-[var(--text-secondary)]">
          <span className="inline-flex items-center gap-1">
            <MapPin className="h-3.5 w-3.5" />
            {job.location}
          </span>
          <span className="inline-flex items-center gap-1">
            <Briefcase className="h-3.5 w-3.5" />
            {job.min_experience_years === 0
              ? "0+ yrs (Fresher/Student friendly)"
              : `${job.min_experience_years}+ yrs exp`}
          </span>
          <span className="font-medium text-[var(--text-primary)]">
            {formatSalary(job.min_salary, job.max_salary, job.salary_currency, job.salary_period)}
          </span>
        </div>

        {job.required_skills.length > 0 ? (
          <div className="mt-3 flex flex-wrap gap-1.5">
            {job.required_skills.slice(0, 6).map((skill) => (
              <Badge key={skill}>{skill}</Badge>
            ))}
          </div>
        ) : null}

        {job.match_explanation ? (
          <p className="mt-3 inline-flex items-center gap-1.5 text-xs text-[var(--text-secondary)]">
            <Sparkles className="h-3.5 w-3.5 shrink-0 text-[var(--accent)]" />
            <span>{job.match_explanation}</span>
          </p>
        ) : null}
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[var(--border-subtle)] pt-3">
        <div className="flex items-center gap-2">
          <Link href={`/jobs/${job.id}`}>
            <Button variant="secondary" size="sm">
              View Details
            </Button>
          </Link>
          {onSave ? (
            <Button variant="ghost" size="sm" onClick={() => onSave(job.id)} disabled={saving}>
              <Bookmark className="h-3.5 w-3.5" />
              Save
            </Button>
          ) : null}
          {onTrack ? (
            <Button variant="ghost" size="sm" onClick={() => onTrack(job.id)} disabled={saving}>
              Track
            </Button>
          ) : null}
        </div>
        <a
          href={job.application_url}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center gap-1 text-xs font-medium text-[var(--accent)] hover:underline"
        >
          Apply Link <ExternalLink className="h-3 w-3" />
        </a>
      </div>
    </Card>
  );
}
