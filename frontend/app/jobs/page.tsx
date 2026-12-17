"use client";

import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Search } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { JobCard } from "@/components/job-card";
import { useAuth } from "@/components/providers";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorBanner,
  Input,
  Select,
  SkeletonList,
} from "@/components/ui/primitives";
import { apiFetch } from "@/lib/api-client";
import type { JobSearchResponse } from "@/types/api";

export default function JobsPage() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const [query, setQuery] = useState("");
  const [mode, setMode] = useState<"hybrid" | "vector" | "keyword">("hybrid");
  const [location, setLocation] = useState("");
  const [workMode, setWorkMode] = useState("");
  const [empType, setEmpType] = useState("");
  const [maxExp, setMaxExp] = useState("");
  const [minSalary, setMinSalary] = useState("");
  const [includeUnknown, setIncludeUnknown] = useState(false);
  const [page, setPage] = useState(1);
  const [feedbackMsg, setFeedbackMsg] = useState<string | null>(null);

  const searchQ = useQuery({
    queryKey: ["jobs-search", query, mode, location, workMode, empType, maxExp, minSalary, includeUnknown, page],
    queryFn: () =>
      apiFetch<JobSearchResponse>("/jobs/search", {
        method: "POST",
        body: JSON.stringify({
          query,
          mode,
          page,
          page_size: 12,
          filters: {
            location: location || null,
            work_mode: workMode || null,
            employment_type: empType || null,
            max_experience_years: maxExp ? Number(maxExp) : null,
            min_salary: minSalary ? Number(minSalary) : null,
            include_unknown_salary: includeUnknown,
            active_only: true,
          },
        }),
      }),
  });

  const handleSave = async (jobId: string) => {
    if (!user) {
      setFeedbackMsg("Sign in to save jobs to your workspace.");
      return;
    }
    await apiFetch("/saved-jobs", { method: "POST", body: JSON.stringify({ job_id: jobId }) });
    setFeedbackMsg("Job saved to your Saved Jobs list.");
    qc.invalidateQueries({ queryKey: ["saved-jobs"] });
  };

  const handleTrack = async (jobId: string) => {
    if (!user) {
      setFeedbackMsg("Sign in to track applications.");
      return;
    }
    await apiFetch("/applications", {
      method: "POST",
      body: JSON.stringify({ job_id: jobId, status: "saved" }),
    });
    setFeedbackMsg("Added to Application Tracker.");
    qc.invalidateQueries({ queryKey: ["applications"] });
  };

  return (
    <AppShell
      title="Job Discovery & Semantic Search"
      subtitle="Hybrid PostgreSQL full-text + pgvector cosine retrieval with Reciprocal Rank Fusion."
      requireAuth={false}
    >
      <Card className="mb-6 space-y-4">
        <div className="flex flex-col gap-2 sm:flex-row">
          <Input
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setPage(1);
            }}
            placeholder="Search by role, concepts, or stack (e.g., AI chatbot development internship)..."
            aria-label="Job search input"
          />
          <Select
            value={mode}
            onChange={(e) => setMode(e.target.value as "hybrid" | "vector" | "keyword")}
            aria-label="Retrieval mode"
          >
            <option value="hybrid">Hybrid (RRF)</option>
            <option value="vector">Vector Semantic</option>
            <option value="keyword">Keyword FTS</option>
          </Select>
        </div>

        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <Input
            value={location}
            onChange={(e) => {
              setLocation(e.target.value);
              setPage(1);
            }}
            placeholder="Location (e.g., Gurugram)"
          />
          <Select
            value={workMode}
            onChange={(e) => {
              setWorkMode(e.target.value);
              setPage(1);
            }}
          >
            <option value="">All work modes</option>
            <option value="remote">Remote</option>
            <option value="hybrid">Hybrid</option>
            <option value="onsite">Onsite</option>
          </Select>
          <Select
            value={empType}
            onChange={(e) => {
              setEmpType(e.target.value);
              setPage(1);
            }}
          >
            <option value="">All employment types</option>
            <option value="internship">Internship</option>
            <option value="full_time">Full-time</option>
            <option value="contract">Contract</option>
          </Select>
          <Input
            type="number"
            min="0"
            value={maxExp}
            onChange={(e) => {
              setMaxExp(e.target.value);
              setPage(1);
            }}
            placeholder="Max yrs exp (e.g., 1)"
          />
          <Input
            type="number"
            min="0"
            value={minSalary}
            onChange={(e) => {
              setMinSalary(e.target.value);
              setPage(1);
            }}
            placeholder="Min salary (e.g., 25000)"
          />
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-[var(--text-secondary)]">
          <label className="inline-flex items-center gap-2 cursor-pointer">
            <input
              type="checkbox"
              checked={includeUnknown}
              onChange={(e) => setIncludeUnknown(e.target.checked)}
            />
            Include undisclosed compensation when filtering by minimum salary
          </label>
          {searchQ.data ? (
            <div className="flex items-center gap-2">
              <Badge>{searchQ.data.total} matches</Badge>
              <Badge tone="accent">mode: {searchQ.data.mode_used}</Badge>
              <span>{searchQ.data.latency_ms} ms</span>
            </div>
          ) : null}
        </div>
      </Card>

      {feedbackMsg ? (
        <div className="mb-4 rounded-lg border border-[var(--accent)]/30 bg-[var(--accent-soft)] px-4 py-2 text-xs text-[var(--accent)]">
          {feedbackMsg}
        </div>
      ) : null}

      {searchQ.data?.degraded_mode && searchQ.data.notice ? (
        <div className="mb-4 rounded-lg border border-amber-500/30 bg-amber-500/10 px-4 py-2 text-xs text-amber-500">
          {searchQ.data.notice}
        </div>
      ) : null}

      {searchQ.error ? (
        <ErrorBanner message="Failed to query job catalog." onRetry={() => searchQ.refetch()} />
      ) : searchQ.isLoading ? (
        <SkeletonList count={4} />
      ) : searchQ.data?.items.length ? (
        <>
          <div className="grid gap-4 md:grid-cols-2">
            {searchQ.data.items.map((job) => (
              <JobCard key={job.id} job={job} onSave={handleSave} onTrack={handleTrack} />
            ))}
          </div>
          <div className="mt-6 flex items-center justify-between">
            <Button
              variant="secondary"
              size="sm"
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
            >
              Previous
            </Button>
            <span className="text-xs text-[var(--text-secondary)]">
              Page {page} of {Math.max(1, Math.ceil(searchQ.data.total / 12))}
            </span>
            <Button
              variant="secondary"
              size="sm"
              disabled={page * 12 >= searchQ.data.total}
              onClick={() => setPage((p) => p + 1)}
            >
              Next
            </Button>
          </div>
        </>
      ) : (
        <EmptyState
          icon={<Search className="h-5 w-5" />}
          title="No matching jobs found"
          description="Try broadening your location, work mode, or minimum salary filters."
        />
      )}
    </AppShell>
  );
}
