"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/app-shell";
import { Button, Card, Input, Select } from "@/components/ui/primitives";
import { apiFetch } from "@/lib/api-client";
import type { ExperienceLevel, Preferences, WorkMode } from "@/types/api";

export default function OnboardingPage() {
  const router = useRouter();
  const [fullName, setFullName] = useState("");
  const [education, setEducation] = useState("B.Tech CSE (AIML)");
  const [graduationYear, setGraduationYear] = useState("2027");
  const [experienceLevel, setExperienceLevel] = useState<ExperienceLevel>("student");
  const [skillsText, setSkillsText] = useState("Python, FastAPI, PostgreSQL, TypeScript, Next.js");
  const [rolesText, setRolesText] = useState("AI Engineering Intern, Python Backend Intern");
  const [locationsText, setLocationsText] = useState("Bengaluru, Gurugram, Remote");
  const [workModes, setWorkModes] = useState<WorkMode[]>(["remote", "hybrid"]);
  const [minSalary, setMinSalary] = useState("25000");
  const [careerGoals, setCareerGoals] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const toggleMode = (m: WorkMode) => {
    setWorkModes((prev) => (prev.includes(m) ? prev.filter((x) => x !== m) : [...prev, m]));
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const splitList = (s: string) => s.split(",").map((x) => x.trim()).filter(Boolean);
      await apiFetch<Preferences>("/preferences", {
        method: "PATCH",
        body: JSON.stringify({
          full_name: fullName || undefined,
          education,
          graduation_year: graduationYear ? Number(graduationYear) : null,
          experience_level: experienceLevel,
          skills: splitList(skillsText),
          preferred_roles: splitList(rolesText),
          preferred_locations: splitList(locationsText),
          work_modes: workModes,
          min_expected_salary: minSalary ? Number(minSalary) : null,
          salary_currency: "INR",
          career_goals: careerGoals,
          onboarding_completed: true,
        }),
      });
      router.push("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save onboarding preferences");
    } finally {
      setSaving(false);
    }
  };

  return (
    <AppShell
      title="Career Onboarding"
      subtitle="Configure your profile once to power personalised job ranking and agent context."
    >
      <Card className="mx-auto max-w-2xl">
        <form onSubmit={handleSave} className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-medium">Full Name</label>
              <Input value={fullName} onChange={(e) => setFullName(e.target.value)} placeholder="Your name" />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Experience Level</label>
              <Select
                className="w-full"
                value={experienceLevel}
                onChange={(e) => setExperienceLevel(e.target.value as ExperienceLevel)}
              >
                <option value="student">Student</option>
                <option value="fresher">Fresher</option>
                <option value="junior">Junior (1-3 yrs)</option>
                <option value="mid">Mid-level (3-5 yrs)</option>
                <option value="senior">Senior (5+ yrs)</option>
              </Select>
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-medium">Education</label>
              <Input value={education} onChange={(e) => setEducation(e.target.value)} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Graduation Year</label>
              <Input type="number" value={graduationYear} onChange={(e) => setGraduationYear(e.target.value)} />
            </div>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium">Technical Skills (comma-separated)</label>
            <Input value={skillsText} onChange={(e) => setSkillsText(e.target.value)} />
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium">Preferred Job Roles (comma-separated)</label>
            <Input value={rolesText} onChange={(e) => setRolesText(e.target.value)} />
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-medium">Preferred Locations</label>
              <Input value={locationsText} onChange={(e) => setLocationsText(e.target.value)} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Minimum Expected Compensation (INR)</label>
              <Input type="number" value={minSalary} onChange={(e) => setMinSalary(e.target.value)} />
            </div>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium">Work Mode Preferences</label>
            <div className="flex gap-2">
              {(["remote", "hybrid", "onsite"] as WorkMode[]).map((m) => (
                <button
                  key={m}
                  type="button"
                  onClick={() => toggleMode(m)}
                  className={`rounded-lg border px-3 py-1.5 text-xs font-medium capitalize cursor-pointer ${
                    workModes.includes(m)
                      ? "border-[var(--accent)] bg-[var(--accent-soft)] text-[var(--accent)]"
                      : "border-[var(--border-subtle)] text-[var(--text-secondary)]"
                  }`}
                >
                  {m}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium">Career Goals</label>
            <textarea
              rows={3}
              value={careerGoals}
              onChange={(e) => setCareerGoals(e.target.value)}
              placeholder="e.g., Land an applied AI or backend systems internship building production LLM tools."
              className="w-full rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-3 text-sm focus:border-[var(--accent)] focus:outline-none"
            />
          </div>

          {error ? <p className="text-xs text-red-500">{error}</p> : null}

          <div className="flex justify-end gap-2">
            <Button type="submit" disabled={saving}>
              {saving ? "Saving..." : "Save & Continue to Dashboard"}
            </Button>
          </div>
        </form>
      </Card>
    </AppShell>
  );
}
