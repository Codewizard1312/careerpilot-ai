"use client";

import React, { useEffect, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Bot, Plus, Send, Trash2, Wrench } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { JobCard } from "@/components/job-card";
import { Badge, Button, Card, EmptyState, Input } from "@/components/ui/primitives";
import { API_BASE_URL, apiFetch, getAuthHeaders } from "@/lib/api-client";
import type {
  ConversationDetail,
  ConversationSummary,
  JobSummary,
  ToolCallSummary,
} from "@/types/api";

interface ChatMessageUI {
  id: string;
  role: "user" | "assistant";
  content: string;
  jobs?: JobSummary[];
  toolCalls?: ToolCallSummary[];
}

const STARTER_PROMPTS = [
  "Find remote AI internships for a third-year CSE student",
  "Show Python backend internships in Gurugram",
  "Find jobs matching my resume",
  "Only show internships paying above ₹30,000 per month",
];

export default function AgentPage() {
  const qc = useQueryClient();
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessageUI[]>([]);
  const [activeConstraints, setActiveConstraints] = useState<Record<string, unknown>>({});
  const [input, setInput] = useState("");
  const [streaming, setStreaming] = useState(false);
  const [statusStage, setStatusStage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const convsQ = useQuery({
    queryKey: ["conversations"],
    queryFn: () => apiFetch<ConversationSummary[]>("/conversations"),
  });

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const cid = params.get("conversation");
    if (cid) {
      loadConversation(cid);
    }
  }, []);

  const loadConversation = async (id: string) => {
    try {
      const detail = await apiFetch<ConversationDetail>(`/conversations/${id}`);
      setConversationId(detail.id);
      setActiveConstraints(detail.active_constraints || {});
      setMessages(
        detail.messages
          .filter((m) => m.role === "user" || m.role === "assistant")
          .map((m) => ({
            id: m.id,
            role: m.role as "user" | "assistant",
            content: m.content,
            jobs: m.structured_payload?.jobs || [],
            toolCalls: m.structured_payload?.tool_calls || [],
          }))
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load conversation");
    }
  };

  const handleDeleteConv = async (id: string) => {
    await apiFetch(`/conversations/${id}`, { method: "DELETE" });
    if (conversationId === id) {
      setConversationId(null);
      setMessages([]);
      setActiveConstraints({});
    }
    qc.invalidateQueries({ queryKey: ["conversations"] });
  };

  const sendMessage = async (textToSend?: string) => {
    const msg = (textToSend ?? input).trim();
    if (!msg || streaming) return;

    setInput("");
    setError(null);
    setStreaming(true);
    setStatusStage("Connecting to LangGraph agent...");

    const userMsgId = `u-${Date.now()}`;
    const assistantMsgId = `a-${Date.now()}`;
    setMessages((prev) => [
      ...prev,
      { id: userMsgId, role: "user", content: msg },
      { id: assistantMsgId, role: "assistant", content: "", jobs: [], toolCalls: [] },
    ]);

    try {
      const headers = await getAuthHeaders();
      const resp = await fetch(`${API_BASE_URL}/chat/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json", ...headers },
        body: JSON.stringify({ message: msg, conversation_id: conversationId }),
      });

      if (!resp.ok || !resp.body) {
        throw new Error(`Stream failed (${resp.status})`);
      }

      const reader = resp.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const events = buffer.split("\n\n");
        buffer = events.pop() || "";

        for (const evtBlock of events) {
          const lines = evtBlock.split("\n");
          let eventName = "message";
          let dataRaw = "";
          for (const ln of lines) {
            if (ln.startsWith("event:")) eventName = ln.slice(6).trim();
            if (ln.startsWith("data:")) dataRaw += ln.slice(5).trim();
          }
          if (!dataRaw) continue;
          const payload = JSON.parse(dataRaw);

          if (eventName === "status") {
            setStatusStage(payload.stage || "Running...");
          } else if (eventName === "tool") {
            setMessages((prev) =>
              prev.map((m) =>
                m.id === assistantMsgId
                  ? { ...m, toolCalls: [...(m.toolCalls || []), payload as ToolCallSummary] }
                  : m
              )
            );
          } else if (eventName === "jobs") {
            setMessages((prev) =>
              prev.map((m) =>
                m.id === assistantMsgId ? { ...m, jobs: payload.jobs as JobSummary[] } : m
              )
            );
          } else if (eventName === "token") {
            setMessages((prev) =>
              prev.map((m) =>
                m.id === assistantMsgId ? { ...m, content: m.content + (payload.text || "") } : m
              )
            );
          } else if (eventName === "done") {
            if (payload.conversation_id) setConversationId(payload.conversation_id);
            if (payload.active_constraints) setActiveConstraints(payload.active_constraints);
            qc.invalidateQueries({ queryKey: ["conversations"] });
          } else if (eventName === "error") {
            setError(payload.message || "Agent execution failed");
          }
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to reach AI Career Agent");
    } finally {
      setStreaming(false);
      setStatusStage(null);
    }
  };

  const handleSaveJob = async (jobId: string) => {
    await apiFetch("/saved-jobs", {
      method: "POST",
      body: JSON.stringify({ job_id: jobId, notes: "Saved from AI Career Agent" }),
    });
    qc.invalidateQueries({ queryKey: ["saved-jobs"] });
  };

  const visibleConstraints = Object.entries(activeConstraints).filter(
    ([k, v]) => v != null && k !== "last_job_ids" && k !== "query"
  );

  return (
    <AppShell
      title="Conversational AI Career Agent"
      subtitle="Multi-turn LangGraph agent with persistent search constraints, typed tool calling, and SSE streaming."
    >
      <div className="grid gap-6 lg:grid-cols-4">
        {/* Thread Sidebar */}
        <Card className="h-fit space-y-3 lg:col-span-1">
          <div className="flex items-center justify-between">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
              Threads
            </h2>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => {
                setConversationId(null);
                setMessages([]);
                setActiveConstraints({});
              }}
            >
              <Plus className="h-3.5 w-3.5" /> New
            </Button>
          </div>
          <div className="space-y-1.5">
            {convsQ.data?.length ? (
              convsQ.data.map((c) => (
                <div
                  key={c.id}
                  className={`flex items-center justify-between rounded-lg px-2.5 py-2 text-xs ${
                    conversationId === c.id
                      ? "bg-[var(--accent-soft)] text-[var(--accent)]"
                      : "hover:bg-[var(--bg-subtle)] text-[var(--text-secondary)]"
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => loadConversation(c.id)}
                    className="min-w-0 flex-1 truncate text-left font-medium cursor-pointer"
                  >
                    {c.title}
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDeleteConv(c.id)}
                    className="ml-2 text-[var(--text-muted)] hover:text-red-500 cursor-pointer"
                    aria-label="Delete conversation"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))
            ) : (
              <p className="text-xs text-[var(--text-muted)]">No saved sessions yet.</p>
            )}
          </div>
        </Card>

        {/* Chat Area */}
        <div className="flex flex-col gap-4 lg:col-span-3">
          {visibleConstraints.length > 0 ? (
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs text-[var(--text-muted)]">Active memory filters:</span>
              {visibleConstraints.map(([k, v]) => (
                <Badge key={k} tone="accent">
                  {k}: {String(v)}
                </Badge>
              ))}
            </div>
          ) : null}

          <Card className="min-h-[420px] space-y-4">
            {messages.length === 0 ? (
              <EmptyState
                icon={<Bot className="h-5 w-5" />}
                title="Start a career discovery session"
                description="Ask in natural language, refine with follow-ups like 'Only remote ones' or 'Increase minimum stipend to ₹25,000', or say 'Save the second job'."
                action={
                  <div className="flex flex-wrap justify-center gap-2">
                    {STARTER_PROMPTS.map((sp) => (
                      <Button key={sp} variant="secondary" size="sm" onClick={() => sendMessage(sp)}>
                        {sp}
                      </Button>
                    ))}
                  </div>
                }
              />
            ) : (
              messages.map((m) => (
                <div key={m.id} className="space-y-3">
                  <div
                    className={`rounded-xl p-4 text-sm leading-relaxed ${
                      m.role === "user"
                        ? "ml-auto max-w-2xl bg-[var(--accent)] text-white"
                        : "border border-[var(--border-subtle)] bg-[var(--bg-subtle)] text-[var(--text-primary)]"
                    }`}
                  >
                    <p className="whitespace-pre-wrap">{m.content || (streaming ? "..." : "")}</p>
                    {m.toolCalls && m.toolCalls.length > 0 ? (
                      <div className="mt-3 flex flex-wrap gap-1.5 border-t border-[var(--border-subtle)] pt-2">
                        {m.toolCalls.map((tc, i) => (
                          <Badge key={`${tc.tool_name}-${i}`} tone={tc.status === "success" ? "success" : "danger"}>
                            <Wrench className="h-3 w-3" />
                            {tc.tool_name} ({tc.latency_ms}ms)
                          </Badge>
                        ))}
                      </div>
                    ) : null}
                  </div>

                  {m.jobs && m.jobs.length > 0 ? (
                    <div className="grid gap-3 md:grid-cols-2">
                      {m.jobs.map((job) => (
                        <JobCard key={job.id} job={job} onSave={handleSaveJob} />
                      ))}
                    </div>
                  ) : null}
                </div>
              ))
            )}
          </Card>

          {statusStage ? <p className="text-xs text-[var(--accent)]">{statusStage}</p> : null}
          {error ? <p className="text-xs text-red-500">{error}</p> : null}

          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage();
            }}
            className="flex gap-2"
          >
            <Input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask CareerPilot AI (e.g., 'Find AI internships in Delhi', then 'Only remote ones')..."
              disabled={streaming}
              aria-label="Message AI Career Agent"
            />
            <Button type="submit" disabled={streaming || !input.trim()}>
              <Send className="h-4 w-4" />
              {streaming ? "Thinking..." : "Send"}
            </Button>
          </form>
        </div>
      </div>
    </AppShell>
  );
}
