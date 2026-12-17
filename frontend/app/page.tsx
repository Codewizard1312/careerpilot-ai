"use client";

import React, { useState } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import {
  ArrowRight,
  Bot,
  CheckCircle2,
  FileSearch,
  Lock,
  Moon,
  Search,
  ShieldCheck,
  Sun,
  Target,
} from "lucide-react";
import { useTheme } from "@/components/providers";
import { Badge, Button, Card, Input } from "@/components/ui/primitives";
import { API_BASE_URL } from "@/lib/api-client";
import { formatSalary } from "@/lib/utils";
import type { JobSummary } from "@/types/api";

const DEMO_QUERIES = [
  "AI chatbot development internship",
  "Python backend internships in Gurugram",
  "Remote Next.js TypeScript intern",
];

export default function LandingPage() {
  const { theme, toggleTheme } = useTheme();
  const [query, setQuery] = useState("AI chatbot development internship");
  const [results, setResults] = useState<JobSummary[]>([]);
  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const runLiveDemoSearch = async (q: string) => {
    setQuery(q);
    setLoading(true);
    setError(null);
    try {
      const resp = await fetch(`${API_BASE_URL}/jobs/search`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: q, mode: "hybrid", page: 1, page_size: 4 }),
      });
      if (!resp.ok) throw new Error(`API returned ${resp.status}`);
      const data = (await resp.json()) as { items: JobSummary[] };
      setResults(data.items);
      setSearched(true);
    } catch {
      setError("Live search API is offline in this environment. Start the backend server to query the 300-job hybrid index.");
      setSearched(true);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[var(--bg-canvas)] text-[var(--text-primary)]">
      <header className="sticky top-0 z-30 border-b border-[var(--border-subtle)] bg-[var(--bg-canvas)]/90 backdrop-blur-sm">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
          <Link href="/" className="flex items-center gap-2.5 font-semibold tracking-tight">
            <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-[var(--accent)] text-xs font-bold text-white">
              CP
            </span>
            <span>CareerPilot AI</span>
          </Link>
          <nav className="hidden items-center gap-6 text-sm text-[var(--text-secondary)] md:flex">
            <a href="#workflow" className="hover:text-[var(--text-primary)]">Workflow</a>
            <a href="#features" className="hover:text-[var(--text-primary)]">Architecture</a>
            <a href="#security" className="hover:text-[var(--text-primary)]">Security</a>
            <Link href="/jobs" className="hover:text-[var(--text-primary)]">Browse Jobs</Link>
          </nav>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={toggleTheme}
              className="rounded-lg p-2 text-[var(--text-secondary)] hover:bg-[var(--bg-subtle)]"
              aria-label="Toggle theme"
            >
              {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            <Link href="/login">
              <Button variant="ghost" size="sm">Sign In</Button>
            </Link>
            <Link href="/signup">
              <Button size="sm">Get Started</Button>
            </Link>
          </div>
        </div>
      </header>

      <section className="mx-auto max-w-6xl px-4 pb-16 pt-14 sm:px-6 lg:pt-20">
        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35 }}
          className="mx-auto max-w-3xl text-center"
        >
          <Badge tone="accent" className="mb-4">
            Hybrid Semantic Search · LangGraph Agent · PostgreSQL pgvector
          </Badge>
          <h1 className="text-3xl font-semibold tracking-tight sm:text-5xl">
            Career discovery built on grounded retrieval, not guesswork.
          </h1>
          <p className="mx-auto mt-4 max-w-2xl text-base text-[var(--text-secondary)]">
            Search internships and engineering roles in natural language, refine filters across multi-turn
            conversations, analyse PDF or DOCX resumes safely, and track every application in one workspace.
          </p>
          <div className="mt-7 flex flex-wrap justify-center gap-3">
            <Link href="/signup">
              <Button size="lg">
                Start Exploring <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
            <Link href="/agent">
              <Button variant="secondary" size="lg">
                Open AI Career Agent
              </Button>
            </Link>
          </div>
        </motion.div>

        <Card className="mx-auto mt-12 max-w-4xl border-[var(--border-strong)] p-6">
          <div className="flex flex-wrap items-center justify-between gap-2 pb-4">
            <div>
              <h2 className="text-sm font-semibold">Interactive Hybrid Search Preview</h2>
              <p className="text-xs text-[var(--text-secondary)]">
                Try a semantic query — matches LLM, NLP, and conversational AI roles even without exact phrase overlap.
              </p>
            </div>
            <Badge>Live /api/v1/jobs/search</Badge>
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              runLiveDemoSearch(query);
            }}
            className="flex flex-col gap-2 sm:flex-row"
          >
            <Input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="e.g., AI chatbot development internship"
              aria-label="Demo job search query"
            />
            <Button type="submit" disabled={loading}>
              <Search className="h-4 w-4" />
              {loading ? "Searching..." : "Run Search"}
            </Button>
          </form>

          <div className="mt-3 flex flex-wrap gap-2">
            {DEMO_QUERIES.map((dq) => (
              <button
                key={dq}
                type="button"
                onClick={() => runLiveDemoSearch(dq)}
                className="rounded-md border border-[var(--border-subtle)] bg-[var(--bg-subtle)] px-2.5 py-1 text-xs text-[var(--text-secondary)] hover:text-[var(--text-primary)] cursor-pointer"
              >
                {dq}
              </button>
            ))}
          </div>

          {error ? (
            <p className="mt-4 rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-600 dark:text-amber-400">
              {error}
            </p>
          ) : null}

          {searched && results.length > 0 ? (
            <div className="mt-5 grid gap-3 sm:grid-cols-2">
              {results.map((job) => (
                <div
                  key={job.id}
                  className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-subtle)] p-3.5"
                >
                  <div className="flex items-start justify-between gap-2">
                    <Link href={`/jobs/${job.id}`} className="text-sm font-semibold hover:text-[var(--accent)]">
                      {job.title}
                    </Link>
                    <Badge tone="accent">{job.work_mode}</Badge>
                  </div>
                  <p className="mt-1 text-xs text-[var(--text-secondary)]">
                    {job.company_name} · {job.location}
                  </p>
                  <p className="mt-1 text-xs font-medium">
                    {formatSalary(job.min_salary, job.max_salary, job.salary_currency, job.salary_period)}
                  </p>
                  {job.match_explanation ? (
                    <p className="mt-2 text-[11px] text-[var(--text-muted)]">{job.match_explanation}</p>
                  ) : null}
                </div>
              ))}
            </div>
          ) : null}
        </Card>
      </section>

      <section id="workflow" className="border-t border-[var(--border-subtle)] bg-[var(--bg-surface)] py-16">
        <div className="mx-auto max-w-6xl px-4 sm:px-6">
          <h2 className="text-2xl font-semibold tracking-tight">How CareerPilot AI works</h2>
          <p className="mt-1 text-sm text-[var(--text-secondary)]">
            Deterministic SQL filtering paired with vector retrieval and structured tool execution.
          </p>
          <div className="mt-8 grid gap-4 md:grid-cols-4">
            {[
              { step: "01", title: "Profile & Resume", desc: "Upload a PDF/DOCX resume, inspect extracted skills, and confirm your preferences before saving." },
              { step: "02", title: "Hybrid Retrieval", desc: "PostgreSQL full-text search and pgvector cosine similarity fused via Reciprocal Rank Fusion." },
              { step: "03", title: "Conversational Refinement", desc: "Follow-up constraints like 'only remote' or 'above ₹25,000' persist cleanly across turns." },
              { step: "04", title: "Track & Benchmark", desc: "Manage applications across a 7-stage Kanban board and verify retrieval/agent quality in Admin Evals." },
            ].map((item) => (
              <Card key={item.step}>
                <span className="font-mono text-xs font-semibold text-[var(--accent)]">{item.step}</span>
                <h3 className="mt-2 text-sm font-semibold">{item.title}</h3>
                <p className="mt-1.5 text-xs leading-relaxed text-[var(--text-secondary)]">{item.desc}</p>
              </Card>
            ))}
          </div>
        </div>
      </section>

      <section id="features" className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
        <div className="grid gap-6 md:grid-cols-3">
          <Card>
            <Bot className="h-5 w-5 text-[var(--accent)]" />
            <h3 className="mt-3 text-base font-semibold">LangGraph Career Agent</h3>
            <p className="mt-1.5 text-xs leading-relaxed text-[var(--text-secondary)]">
              9-node state graph executing 12 typed, schema-validated tools with bounded loop limits, SSE streaming,
              and user-isolated PostgreSQL memory.
            </p>
          </Card>
          <Card>
            <FileSearch className="h-5 w-5 text-[var(--accent)]" />
            <h3 className="mt-3 text-base font-semibold">Grounded Resume Intelligence</h3>
            <p className="mt-1.5 text-xs leading-relaxed text-[var(--text-secondary)]">
              Extracts skills, projects, and experience into Pydantic schemas without inventing credentials, then
              identifies role-specific gaps and keywords.
            </p>
          </Card>
          <Card>
            <Target className="h-5 w-5 text-[var(--accent)]" />
            <h3 className="mt-3 text-base font-semibold">Transparent Heuristic Ranking</h3>
            <p className="mt-1.5 text-xs leading-relaxed text-[var(--text-secondary)]">
              Combines semantic relevance (35%), skills (30%), role fit (15%), experience (10%), location/mode (5%),
              and freshness (5%) with explicit score breakdowns.
            </p>
          </Card>
        </div>
      </section>

      <section id="security" className="border-t border-[var(--border-subtle)] bg-[var(--bg-surface)] py-16">
        <div className="mx-auto max-w-6xl px-4 sm:px-6">
          <div className="grid gap-8 md:grid-cols-2 md:items-center">
            <div>
              <Badge tone="success" className="mb-3">Security & Privacy First</Badge>
              <h2 className="text-2xl font-semibold tracking-tight">
                Your career data stays isolated, exportable, and deletable.
              </h2>
              <p className="mt-2 text-sm text-[var(--text-secondary)]">
                Built with Supabase JWT verification, PostgreSQL Row Level Security, parameterised queries,
                and prompt-injection isolation for untrusted resumes and job descriptions.
              </p>
            </div>
            <div className="grid gap-3">
              {[
                { icon: Lock, text: "Row Level Security (auth.uid() = user_id) on all personal tables" },
                { icon: ShieldCheck, text: "Zero LLM API keys exposed to browser code; secret redaction in logs" },
                { icon: CheckCircle2, text: "One-click JSON data export, conversation deletion, and account removal" },
              ].map((row) => (
                <Card key={row.text} className="flex items-center gap-3 p-4">
                  <row.icon className="h-4 w-4 shrink-0 text-[var(--accent)]" />
                  <span className="text-xs text-[var(--text-secondary)]">{row.text}</span>
                </Card>
              ))}
            </div>
          </div>
        </div>
      </section>

      <footer className="border-t border-[var(--border-subtle)] py-8">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-4 text-xs text-[var(--text-muted)] sm:px-6">
          <span>CareerPilot AI · Built by Ayush Bhushan · Demonstration catalog uses clearly labelled synthetic jobs</span>
          <div className="flex gap-4">
            <Link href="/jobs" className="hover:text-[var(--text-primary)]">Jobs</Link>
            <Link href="/login" className="hover:text-[var(--text-primary)]">Login</Link>
            <Link href="/signup" className="hover:text-[var(--text-primary)]">Sign Up</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
