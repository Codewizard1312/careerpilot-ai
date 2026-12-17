import React from "react";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { JobCard } from "@/components/job-card";
import { formatSalary } from "@/lib/utils";
import type { JobSummary } from "@/types/api";

const SAMPLE_JOB: JobSummary = {
  id: "job-1",
  external_id: "cp-demo-0001",
  title: "AI Chatbot Development Intern",
  company_name: "Kinetix AI Labs",
  company_industry: "AI & Applied ML",
  location: "Bengaluru, India",
  work_mode: "remote",
  employment_type: "internship",
  min_experience_years: 0,
  max_experience_years: 1,
  min_salary: 30000,
  max_salary: 40000,
  salary_currency: "INR",
  salary_period: "monthly",
  required_skills: ["Python", "LLM", "FastAPI"],
  preferred_skills: ["LangGraph"],
  application_url: "https://careers.example.test/jobs/cp-demo-0001",
  source: "synthetic_demo",
  is_synthetic: true,
  posted_at: "2026-12-15T10:00:00Z",
  expires_at: "2027-01-30T10:00:00Z",
  is_active: true,
  score: 0.89,
  keyword_score: 0.72,
  semantic_score: 0.91,
  match_explanation: "Matched via semantic alignment (0.91); skills: Python, LLM",
};

describe("formatSalary", () => {
  it("formats INR monthly range and handles undisclosed salary", () => {
    expect(formatSalary(30000, 40000, "INR", "monthly")).toContain("₹30,000");
    expect(formatSalary(null, null, "INR", "unknown")).toBe("Compensation undisclosed");
  });
});

describe("JobCard", () => {
  it("renders job title, company, synthetic badge, and explanation", () => {
    render(<JobCard job={SAMPLE_JOB} />);
    expect(screen.getByText("AI Chatbot Development Intern")).toBeInTheDocument();
    expect(screen.getByText(/Kinetix AI Labs/)).toBeInTheDocument();
    expect(screen.getByText("Demo Listing")).toBeInTheDocument();
    expect(screen.getByText(/semantic alignment/)).toBeInTheDocument();
  });
});
