"use client";

import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { BarChart3, Play } from "lucide-react";
import { Bar, BarChart, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { AppShell } from "@/components/app-shell";
import { Badge, Button, Card, EmptyState, ErrorBanner, SkeletonList } from "@/components/ui/primitives";
import { apiFetch } from "@/lib/api-client";

interface EvalRun {
  id: string;
  name: string;
  retrieval_mode: string;
  llm_provider: string;
  llm_model: string;
  embedding_model: string;
  dataset_version: string;
  started_at: string;
  summary_metrics: {
    total_cases: number;
    passed_cases: number;
    overall_pass_rate: number;
    precision_at_5: number;
    recall_at_5: number;
    mrr: number;
    ndcg_at_5: number;
    tool_call_accuracy: number;
    json_validation_success_rate: number;
    avg_latency_ms: number;
    retrieval_comparison?: Record<
      string,
      { precision_at_5: number; recall_at_5: number; mrr: number; ndcg_at_5: number; avg_latency_ms: number }
    >;
  };
}

interface AdminEvalsResponse {
  evaluation_runs: EvalRun[];
  ingestion_runs: Array<{
    id: string;
    source: string;
    status: string;
    total_seen: number;
    inserted_count: number;
    updated_count: number;
    skipped_count: number;
    expired_count: number;
    started_at: string;
  }>;
}

export default function AdminPage() {
  const qc = useQueryClient();
  const [running, setRunning] = useState(false);

  const evalQ = useQuery({
    queryKey: ["admin-evaluations"],
    queryFn: () => apiFetch<AdminEvalsResponse>("/admin/evaluations"),
    retry: false,
  });

  const handleRunEval = async () => {
    setRunning(true);
    try {
      await apiFetch("/admin/evaluations/run", { method: "POST" });
      qc.invalidateQueries({ queryKey: ["admin-evaluations"] });
    } finally {
      setRunning(false);
    }
  };

  const latest = evalQ.data?.evaluation_runs?.[0];
  const compChart = Object.entries(latest?.summary_metrics?.retrieval_comparison || {}).map(
    ([mode, stats]) => ({
      mode,
      "Precision@5": Number((stats.precision_at_5 * 100).toFixed(1)),
      MRR: Number((stats.mrr * 100).toFixed(1)),
      "NDCG@5": Number((stats.ndcg_at_5 * 100).toFixed(1)),
    })
  );

  return (
    <AppShell
      title="Admin & Evaluation Dashboard"
      subtitle="Protected benchmark console displaying real recorded retrieval, agent, and ingestion telemetry."
    >
      {evalQ.error ? (
        <ErrorBanner
          message={
            evalQ.error instanceof Error
              ? `${evalQ.error.message} (Admin email required in ADMIN_EMAILS)`
              : "Admin access required."
          }
        />
      ) : evalQ.isLoading ? (
        <SkeletonList count={3} />
      ) : (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className="text-xs text-[var(--text-secondary)]">
              All metrics below come directly from PostgreSQL `evaluation_runs` and `ingestion_runs`.
            </p>
            <Button size="sm" onClick={handleRunEval} disabled={running}>
              <Play className="h-3.5 w-3.5" />
              {running ? "Running 60-case benchmark..." : "Run Evaluation Suite"}
            </Button>
          </div>

          {latest ? (
            <>
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
                <Card>
                  <p className="text-xs text-[var(--text-muted)]">Overall Pass Rate</p>
                  <p className="mt-1 text-2xl font-semibold">
                    {(latest.summary_metrics.overall_pass_rate * 100).toFixed(1)}%
                  </p>
                  <p className="text-[11px] text-[var(--text-secondary)]">
                    {latest.summary_metrics.passed_cases}/{latest.summary_metrics.total_cases} cases
                  </p>
                </Card>
                <Card>
                  <p className="text-xs text-[var(--text-muted)]">Hybrid Precision@5</p>
                  <p className="mt-1 text-2xl font-semibold">
                    {latest.summary_metrics.precision_at_5.toFixed(3)}
                  </p>
                </Card>
                <Card>
                  <p className="text-xs text-[var(--text-muted)]">Hybrid NDCG@5</p>
                  <p className="mt-1 text-2xl font-semibold">
                    {latest.summary_metrics.ndcg_at_5.toFixed(3)}
                  </p>
                </Card>
                <Card>
                  <p className="text-xs text-[var(--text-muted)]">Tool Accuracy</p>
                  <p className="mt-1 text-2xl font-semibold">
                    {(latest.summary_metrics.tool_call_accuracy * 100).toFixed(0)}%
                  </p>
                </Card>
                <Card>
                  <p className="text-xs text-[var(--text-muted)]">JSON Validity</p>
                  <p className="mt-1 text-2xl font-semibold">
                    {(latest.summary_metrics.json_validation_success_rate * 100).toFixed(0)}%
                  </p>
                </Card>
              </div>

              {compChart.length > 0 ? (
                <Card>
                  <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                    <h2 className="text-sm font-semibold">Retrieval Mode Comparison (%)</h2>
                    <Badge tone="accent">
                      {latest.llm_provider} · {latest.embedding_model} · {latest.dataset_version}
                    </Badge>
                  </div>
                  <div className="h-64 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={compChart}>
                        <XAxis dataKey="mode" tick={{ fontSize: 11 }} />
                        <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                        <Tooltip />
                        <Legend />
                        <Bar dataKey="Precision@5" fill="#6366f1" radius={[4, 4, 0, 0]} />
                        <Bar dataKey="MRR" fill="#10b981" radius={[4, 4, 0, 0]} />
                        <Bar dataKey="NDCG@5" fill="#f59e0b" radius={[4, 4, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </Card>
              ) : null}
            </>
          ) : (
            <EmptyState
              icon={<BarChart3 className="h-5 w-5" />}
              title="No evaluation runs recorded yet"
              description="Click 'Run Evaluation Suite' to benchmark retrieval and agent metrics against the 60-case dataset."
            />
          )}

          <Card>
            <h2 className="mb-3 text-sm font-semibold">Recent Job Ingestion Runs</h2>
            {evalQ.data?.ingestion_runs.length ? (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-[var(--border-subtle)] text-[var(--text-muted)]">
                      <th className="py-2 pr-4">Source</th>
                      <th className="py-2 pr-4">Status</th>
                      <th className="py-2 pr-4">Seen</th>
                      <th className="py-2 pr-4">Inserted</th>
                      <th className="py-2 pr-4">Updated</th>
                      <th className="py-2 pr-4">Skipped</th>
                      <th className="py-2">Expired</th>
                    </tr>
                  </thead>
                  <tbody>
                    {evalQ.data.ingestion_runs.map((ir) => (
                      <tr key={ir.id} className="border-b border-[var(--border-subtle)]">
                        <td className="py-2 pr-4 font-medium">{ir.source}</td>
                        <td className="py-2 pr-4"><Badge tone="success">{ir.status}</Badge></td>
                        <td className="py-2 pr-4">{ir.total_seen}</td>
                        <td className="py-2 pr-4">{ir.inserted_count}</td>
                        <td className="py-2 pr-4">{ir.updated_count}</td>
                        <td className="py-2 pr-4">{ir.skipped_count}</td>
                        <td className="py-2">{ir.expired_count}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-xs text-[var(--text-muted)]">No ingestion runs logged yet.</p>
            )}
          </Card>
        </div>
      )}
    </AppShell>
  );
}
