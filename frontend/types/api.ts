export type WorkMode = "remote" | "hybrid" | "onsite";
export type EmploymentType = "internship" | "full_time" | "part_time" | "contract";
export type ExperienceLevel = "student" | "fresher" | "junior" | "mid" | "senior";
export type ApplicationStatus =
  | "saved"
  | "applied"
  | "assessment"
  | "interview"
  | "offer"
  | "rejected"
  | "withdrawn";

export interface Profile {
  id: string;
  email: string;
  full_name: string;
  avatar_url: string | null;
  role: "user" | "admin";
  created_at: string;
  updated_at: string;
}

export interface Preferences {
  user_id: string;
  education: string;
  graduation_year: number | null;
  experience_level: ExperienceLevel;
  preferred_roles: string[];
  preferred_locations: string[];
  work_modes: WorkMode[];
  min_expected_salary: number | null;
  salary_currency: string;
  career_goals: string;
  skills: string[];
  onboarding_completed: boolean;
  updated_at: string;
}

export interface JobSummary {
  id: string;
  external_id: string;
  title: string;
  company_name: string;
  company_industry: string;
  location: string;
  work_mode: WorkMode;
  employment_type: EmploymentType;
  min_experience_years: number;
  max_experience_years: number | null;
  min_salary: number | null;
  max_salary: number | null;
  salary_currency: string;
  salary_period: string;
  required_skills: string[];
  preferred_skills: string[];
  application_url: string;
  source: string;
  is_synthetic: boolean;
  posted_at: string;
  expires_at: string | null;
  is_active: boolean;
  score: number | null;
  keyword_score: number | null;
  semantic_score: number | null;
  match_explanation: string | null;
}

export interface JobDetail extends JobSummary {
  description: string;
  company_size: string;
  company_hq: string;
  last_verified_at: string;
}

export interface JobSearchResponse {
  items: JobSummary[];
  total: number;
  page: number;
  page_size: number;
  mode_used: string;
  degraded_mode: boolean;
  notice: string | null;
  latency_ms: number;
}

export interface ExtractedResumeData {
  candidate_name: string;
  education: string[];
  technical_skills: string[];
  projects: string[];
  work_experience: string[];
  certifications: string[];
  achievements: string[];
  preferred_or_inferred_roles: string[];
  experience_level: ExperienceLevel;
}

export interface ResumeRecord {
  id: string;
  user_id: string;
  filename: string;
  file_type: "pdf" | "docx";
  file_size_bytes: number;
  status: string;
  summary: string;
  extracted_data: ExtractedResumeData;
  analysis_data: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface ResumeAnalysis {
  resume_id: string;
  summary: string;
  extracted_skills: string[];
  missing_skills: string[];
  improvement_suggestions: string[];
  keyword_recommendations: string[];
  compatible_jobs: Array<{
    job_id: string;
    title: string;
    company_name: string;
    compatibility_score: number;
    matched_skills: string[];
    missing_skills: string[];
    note: string;
  }>;
  degraded_mode: boolean;
}

export interface RecommendationItem {
  job: JobSummary;
  compatibility_score: number;
  matched_skills: string[];
  missing_skills: string[];
  explanation: string;
  eligibility_concerns: string[];
  score_breakdown: {
    semantic_relevance: number;
    skill_compatibility: number;
    role_preference: number;
    experience_compatibility: number;
    location_and_work_mode: number;
    freshness: number;
    feedback_adjustment: number;
  };
  disclaimer: string;
}

export interface RecommendationsResponse {
  items: RecommendationItem[];
  total: number;
  weights: Record<string, number>;
  degraded_mode: boolean;
}

export interface SavedJobItem {
  id: string;
  job_id: string;
  notes: string;
  created_at: string;
  job: JobSummary;
}

export interface ApplicationItem {
  id: string;
  job_id: string;
  status: ApplicationStatus;
  notes: string;
  applied_at: string | null;
  interview_at: string | null;
  position_order: number;
  created_at: string;
  updated_at: string;
  job: JobSummary;
  history: Array<{
    id: string;
    from_status: string | null;
    to_status: string;
    note: string;
    changed_at: string;
  }>;
}

export interface ApplicationsResponse {
  items: ApplicationItem[];
  counts_by_status: Record<string, number>;
  total: number;
}

export interface ToolCallSummary {
  tool_name: string;
  arguments: Record<string, unknown>;
  status: string;
  latency_ms: number;
  summary: string;
}

export interface ConversationSummary {
  id: string;
  title: string;
  summary: string;
  active_constraints: Record<string, unknown>;
  last_message_at: string;
  created_at: string;
}

export interface ConversationDetail extends ConversationSummary {
  messages: Array<{
    id: string;
    role: string;
    content: string;
    structured_payload: {
      jobs?: JobSummary[];
      tool_calls?: ToolCallSummary[];
    };
    created_at: string;
  }>;
  tool_calls: ToolCallSummary[];
}
