"use client";

import React from "react";
import Link from "next/link";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { History, MessageSquare, Trash2 } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { Badge, Button, Card, EmptyState, ErrorBanner, SkeletonList } from "@/components/ui/primitives";
import { apiFetch } from "@/lib/api-client";
import type { ConversationSummary } from "@/types/api";

export default function HistoryPage() {
  const qc = useQueryClient();
  const convQ = useQuery({
    queryKey: ["conversations"],
    queryFn: () => apiFetch<ConversationSummary[]>("/conversations"),
  });

  const handleDelete = async (id: string) => {
    await apiFetch(`/conversations/${id}`, { method: "DELETE" });
    qc.invalidateQueries({ queryKey: ["conversations"] });
  };

  return (
    <AppShell
      title="Search & Conversation History"
      subtitle="Review, resume, or permanently delete your conversational memory threads."
    >
      {convQ.error ? (
        <ErrorBanner message="Failed to load conversation history." onRetry={() => convQ.refetch()} />
      ) : convQ.isLoading ? (
        <SkeletonList count={3} />
      ) : convQ.data?.length ? (
        <div className="space-y-3">
          {convQ.data.map((conv) => (
            <Card key={conv.id} className="flex flex-wrap items-center justify-between gap-4">
              <div className="min-w-0 flex-1 space-y-1">
                <div className="flex items-center gap-2">
                  <MessageSquare className="h-4 w-4 text-[var(--accent)]" />
                  <h2 className="truncate text-sm font-semibold">{conv.title}</h2>
                </div>
                {conv.summary ? (
                  <p className="text-xs text-[var(--text-secondary)]">{conv.summary}</p>
                ) : null}
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {Object.entries(conv.active_constraints || {})
                    .filter(([k, v]) => v != null && k !== "last_job_ids" && k !== "query")
                    .map(([k, v]) => (
                      <Badge key={k}>{k}: {String(v)}</Badge>
                    ))}
                </div>
              </div>
              <div className="flex items-center gap-2">
                <Link href={`/agent?conversation=${conv.id}`}>
                  <Button size="sm" variant="secondary">Resume Thread</Button>
                </Link>
                <Button size="sm" variant="ghost" onClick={() => handleDelete(conv.id)}>
                  <Trash2 className="h-3.5 w-3.5" /> Delete
                </Button>
              </div>
            </Card>
          ))}
        </div>
      ) : (
        <EmptyState
          icon={<History className="h-5 w-5" />}
          title="No conversation history"
          description="Your AI career agent sessions and search constraints will appear here."
          action={<Link href="/agent"><Button size="sm">Start a Session</Button></Link>}
        />
      )}
    </AppShell>
  );
}
