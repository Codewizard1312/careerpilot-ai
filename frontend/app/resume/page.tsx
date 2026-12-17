"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, FileText, Sparkles, Upload } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { Badge, Button, Card, EmptyState, ErrorBanner, Input, SkeletonList } from "@/components/ui/primitives";
import { apiFetch } from "@/lib/api-client";
import type { ExtractedResumeData, ResumeAnalysis, ResumeRecord } from "@/types/api";

export default function ResumePage() {
  const qc = useQueryClient();
  const [uploading, setUploading] = useState(false);
  const [selected, setSelected] = useState<ResumeRecord | null>(null);
  const [editSkills, setEditSkills] = useState("");
  const [editRoles, setEditRoles] = useState("");
  const [analysis, setAnalysis] = useState<ResumeAnalysis | null>(null);
  const [analysing, setAnalysing] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const resumesQ = useQuery({
    queryKey: ["resumes"],
    queryFn: () => apiFetch<ResumeRecord[]>("/resumes"),
  });

  const selectResume = (r: ResumeRecord) => {
    setSelected(r);
    setEditSkills((r.extracted_data.technical_skills || []).join(", "));
    setEditRoles((r.extracted_data.preferred_or_inferred_roles || []).join(", "));
    setAnalysis(null);
  };

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setError(null);
    setMsg(null);
    try {
      const form = new FormData();
      form.append("file", file);
      const created = await apiFetch<ResumeRecord>("/resumes/upload", {
        method: "POST",
        body: form,
      });
      selectResume(created);
      setMsg("Resume parsed! Review the extracted skills below and click Verify & Sync.");
      qc.invalidateQueries({ queryKey: ["resumes"] });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setUploading(false);
    }
  };

  const handleSaveReview = async () => {
    if (!selected) return;
    setError(null);
    const updatedData: ExtractedResumeData = {
      ...selected.extracted_data,
      technical_skills: editSkills.split(",").map((s) => s.trim()).filter(Boolean),
      preferred_or_inferred_roles: editRoles.split(",").map((s) => s.trim()).filter(Boolean),
    };
    const saved = await apiFetch<ResumeRecord>(`/resumes/${selected.id}`, {
      method: "PATCH",
      body: JSON.stringify({ extracted_data: updatedData, sync_skills_to_profile: true }),
    });
    selectResume(saved);
    setMsg("Reviewed resume saved and skills synced to your profile.");
    qc.invalidateQueries({ queryKey: ["resumes"] });
    qc.invalidateQueries({ queryKey: ["preferences"] });
  };

  const handleAnalyse = async () => {
    if (!selected) return;
    setAnalysing(true);
    setError(null);
    try {
      const out = await apiFetch<ResumeAnalysis>(`/resumes/${selected.id}/analyse`, {
        method: "POST",
        body: JSON.stringify({}),
      });
      setAnalysis(out);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Analysis failed");
    } finally {
      setAnalysing(false);
    }
  };

  const activeResume = selected || resumesQ.data?.[0] || null;

  return (
    <AppShell
      title="Resume Intelligence"
      subtitle="Upload a PDF or DOCX resume (max 5 MB), review extracted information, and analyse role compatibility."
    >
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-4">
          <Card>
            <h2 className="text-sm font-semibold">Upload Resume (PDF or DOCX)</h2>
            <p className="mt-1 text-xs text-[var(--text-secondary)]">
              Resume contents are processed strictly as untrusted data and never shared with other users.
            </p>
            <label className="mt-4 flex cursor-pointer items-center justify-center gap-2 rounded-lg border border-dashed border-[var(--border-strong)] bg-[var(--bg-subtle)] px-4 py-6 text-xs font-medium hover:border-[var(--accent)]">
              <Upload className="h-4 w-4 text-[var(--accent)]" />
              <span>{uploading ? "Extracting & parsing..." : "Choose PDF or DOCX file"}</span>
              <input
                type="file"
                accept=".pdf,.docx"
                onChange={handleUpload}
                className="hidden"
                disabled={uploading}
              />
            </label>
          </Card>

          <Card className="space-y-2">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
              Uploaded Resumes
            </h2>
            {resumesQ.isLoading ? (
              <SkeletonList count={2} />
            ) : resumesQ.data?.length ? (
              resumesQ.data.map((r) => (
                <button
                  key={r.id}
                  type="button"
                  onClick={() => selectResume(r)}
                  className={`flex w-full items-center justify-between rounded-lg border px-3 py-2 text-left text-xs cursor-pointer ${
                    activeResume?.id === r.id
                      ? "border-[var(--accent)] bg-[var(--accent-soft)]"
                      : "border-[var(--border-subtle)] hover:bg-[var(--bg-subtle)]"
                  }`}
                >
                  <span className="truncate font-medium">{r.filename}</span>
                  <Badge tone={r.status === "verified" ? "success" : "neutral"}>{r.status}</Badge>
                </button>
              ))
            ) : (
              <p className="text-xs text-[var(--text-muted)]">No resumes uploaded yet.</p>
            )}
          </Card>
        </div>

        <div className="space-y-6 lg:col-span-2">
          {error ? <ErrorBanner message={error} /> : null}
          {msg ? (
            <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-2.5 text-xs text-emerald-500">
              {msg}
            </div>
          ) : null}

          {!activeResume ? (
            <EmptyState
              icon={<FileText className="h-5 w-5" />}
              title="No resume selected"
              description="Upload a PDF or DOCX resume to inspect extracted skills, verify details, and get role-specific feedback."
            />
          ) : (
            <>
              <Card className="space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h2 className="text-base font-semibold">{activeResume.filename}</h2>
                    <p className="text-xs text-[var(--text-secondary)]">{activeResume.summary}</p>
                  </div>
                  <Badge tone="accent">{activeResume.extracted_data.experience_level}</Badge>
                </div>

                <div>
                  <label className="mb-1 block text-xs font-medium">
                    Extracted Technical Skills (review & edit before saving)
                  </label>
                  <Input
                    value={selected ? editSkills : (activeResume.extracted_data.technical_skills || []).join(", ")}
                    onChange={(e) => {
                      if (!selected) selectResume(activeResume);
                      setEditSkills(e.target.value);
                    }}
                  />
                </div>

                <div>
                  <label className="mb-1 block text-xs font-medium">Inferred / Target Roles</label>
                  <Input
                    value={selected ? editRoles : (activeResume.extracted_data.preferred_or_inferred_roles || []).join(", ")}
                    onChange={(e) => {
                      if (!selected) selectResume(activeResume);
                      setEditRoles(e.target.value);
                    }}
                  />
                </div>

                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <h3 className="mb-1 text-xs font-semibold text-[var(--text-muted)]">Education</h3>
                    <ul className="list-disc space-y-1 pl-4 text-xs text-[var(--text-secondary)]">
                      {(activeResume.extracted_data.education || []).length
                        ? activeResume.extracted_data.education.map((ed, i) => <li key={i}>{ed}</li>)
                        : <li>None extracted</li>}
                    </ul>
                  </div>
                  <div>
                    <h3 className="mb-1 text-xs font-semibold text-[var(--text-muted)]">Projects</h3>
                    <ul className="list-disc space-y-1 pl-4 text-xs text-[var(--text-secondary)]">
                      {(activeResume.extracted_data.projects || []).length
                        ? activeResume.extracted_data.projects.map((p, i) => <li key={i}>{p}</li>)
                        : <li>None extracted</li>}
                    </ul>
                  </div>
                </div>

                <div className="flex flex-wrap gap-2 pt-2">
                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={() => {
                      if (!selected) selectResume(activeResume);
                      handleSaveReview();
                    }}
                  >
                    <CheckCircle2 className="h-3.5 w-3.5" /> Verify & Sync to Profile
                  </Button>
                  <Button
                    size="sm"
                    disabled={analysing}
                    onClick={() => {
                      if (!selected) selectResume(activeResume);
                      handleAnalyse();
                    }}
                  >
                    <Sparkles className="h-3.5 w-3.5" />
                    {analysing ? "Analysing..." : "Run Compatibility & Gap Analysis"}
                  </Button>
                </div>
              </Card>

              {analysis ? (
                <Card className="space-y-4">
                  <h2 className="text-base font-semibold">Resume Compatibility & Suggestions</h2>
                  <div>
                    <h3 className="mb-1.5 text-xs font-semibold text-[var(--text-muted)]">
                      Evidence-Based Suggestions
                    </h3>
                    <ul className="list-disc space-y-1 pl-4 text-xs text-[var(--text-secondary)]">
                      {analysis.improvement_suggestions.map((s, i) => <li key={i}>{s}</li>)}
                    </ul>
                  </div>
                  <div>
                    <h3 className="mb-1.5 text-xs font-semibold text-[var(--text-muted)]">
                      Role Keyword Recommendations
                    </h3>
                    <div className="flex flex-wrap gap-1.5">
                      {analysis.keyword_recommendations.map((kw) => <Badge key={kw} tone="warning">{kw}</Badge>)}
                    </div>
                  </div>
                  <div>
                    <h3 className="mb-2 text-xs font-semibold text-[var(--text-muted)]">
                      Top Compatible Opportunities (Heuristic Estimate)
                    </h3>
                    <div className="space-y-2">
                      {analysis.compatible_jobs.map((cj) => (
                        <div
                          key={cj.job_id}
                          className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-subtle)] p-3 text-xs"
                        >
                          <div>
                            <Link href={`/jobs/${cj.job_id}`} className="font-semibold hover:text-[var(--accent)]">
                              {cj.title}
                            </Link>
                            <p className="text-[var(--text-secondary)]">{cj.company_name}</p>
                            {cj.missing_skills.length > 0 ? (
                              <p className="mt-0.5 text-[11px] text-[var(--text-muted)]">
                                Missing: {cj.missing_skills.join(", ")}
                              </p>
                            ) : null}
                          </div>
                          <Badge tone="accent">{cj.compatibility_score}%</Badge>
                        </div>
                      ))}
                    </div>
                  </div>
                </Card>
              ) : null}
            </>
          )}
        </div>
      </div>
    </AppShell>
  );
}
