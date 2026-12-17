"use client";

import React, { useEffect, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { AppShell } from "@/components/app-shell";
import { Button, Card, ErrorBanner, Input, Select, SkeletonList } from "@/components/ui/primitives";
import { apiFetch } from "@/lib/api-client";
import type { ExperienceLevel, Preferences, WorkMode } from "@/types/api";

export default function ProfilePage() {
  const qc = useQueryClient();
  const prefQ = useQuery({
    queryKey: ["preferences"],
    queryFn: () => apiFetch<Preferences>("/preferences"),
  });

  const [education, setEducation] = useState("");
  const [graduationYear, setGraduationYear] = useState("");
  const [experienceLevel, setExperienceLevel] = useState<ExperienceLevel>("student");
  const [skillsText, setSkillsText] = useState("");
  const [rolesText, setRolesText] = useState("");
  const [locationsText, setLocationsText] = useState("");
  const [workModes, setWorkModes] = useState<WorkMode[]>([]);
  const [minSalary, setMinSalary] = useState("");
  const [careerGoals, setCareerGoals] = useState("");
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!prefQ.data) return;
    setEducation(prefQ.data.education || "");
    setGraduationYear(prefQ.data.graduation_year ? String(prefQ.data.graduation_year) : "");
    setExperienceLevel(prefQ.data.experience_level);
    setSkillsText((prefQ.data.skills || []).join(", "));
    setRolesText((prefQ.data.preferred_roles || []).join(", "));
    setLocationsText((prefQ.data.preferred_locations || []).join(", "));
    setWorkModes(prefQ.data.work_modes || []);
    setMinSalary(prefQ.data.min_expected_salary ? String(prefQ.data.min_expected_salary) : "");
    setCareerGoals(prefQ.data.career_goals || "");
  }, [prefQ.data]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavedMsg(null);
    const split = (s: string) => s.split(",").map((x) => x.trim()).filter(Boolean);
    await apiFetch("/preferences", {
      method: "PATCH",
      body: JSON.stringify({
        education,
        graduation_year: graduationYear ? Number(graduationYear) : null,
        experience_level: experienceLevel,
        skills: split(skillsText),
        preferred_roles: split(rolesText),
        preferred_locations: split(locationsText),
        work_modes: workModes,
        min_expected_salary: minSalary ? Number(minSalary) : null,
        career_goals: careerGoals,
        onboarding_completed: true,
      }),
    });
    setSavedMsg("Profile and preferences saved.");
    qc.invalidateQueries({ queryKey: ["preferences"] });
    qc.invalidateQueries({ queryKey: ["recommendations"] });
  };

  return (
    <AppShell
      title="Career Profile & Preferences"
      subtitle="Keep your skills, target roles, and compensation filters current."
    >
      {prefQ.error ? (
        <ErrorBanner message="Failed to load profile." onRetry={() => prefQ.refetch()} />
      ) : prefQ.isLoading ? (
        <SkeletonList count={2} />
      ) : (
        <Card className="mx-auto max-w-2xl">
          <form onSubmit={handleSave} className="space-y-4">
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
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs font-medium">Experience Level</label>
                <Select
                  className="w-full"
                  value={experienceLevel}
                  onChange={(e) => setExperienceLevel(e.target.value as ExperienceLevel)}
                >
                  <option value="student">Student</option>
                  <option value="fresher">Fresher</option>
                  <option value="junior">Junior</option>
                  <option value="mid">Mid</option>
                  <option value="senior">Senior</option>
                </Select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium">Minimum Salary (INR)</label>
                <Input type="number" value={minSalary} onChange={(e) => setMinSalary(e.target.value)} />
              </div>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Skills (comma-separated)</label>
              <Input value={skillsText} onChange={(e) => setSkillsText(e.target.value)} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Preferred Roles (comma-separated)</label>
              <Input value={rolesText} onChange={(e) => setRolesText(e.target.value)} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Preferred Locations (comma-separated)</label>
              <Input value={locationsText} onChange={(e) => setLocationsText(e.target.value)} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Work Modes</label>
              <div className="flex gap-2">
                {(["remote", "hybrid", "onsite"] as WorkMode[]).map((m) => (
                  <button
                    key={m}
                    type="button"
                    onClick={() =>
                      setWorkModes((prev) =>
                        prev.includes(m) ? prev.filter((x) => x !== m) : [...prev, m]
                      )
                    }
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
                className="w-full rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-3 text-sm"
              />
            </div>
            {savedMsg ? <p className="text-xs text-emerald-500">{savedMsg}</p> : null}
            <Button type="submit">Save Changes</Button>
          </form>
        </Card>
      )}
    </AppShell>
  );
}
