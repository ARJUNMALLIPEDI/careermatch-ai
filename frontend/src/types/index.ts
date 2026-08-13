/**
 * Types mirror the backend's Pydantic response models field-for-field,
 * including snake_case key names -- FastAPI serializes Python field names
 * as-is (no camelCase alias generator is configured), so keeping the
 * wire format here avoids a mapping layer that could silently drift out
 * of sync with `backend/app/schemas/*.py`.
 */

export type UUID = string;

export interface Resume {
  id: UUID;
  filename: string;
  skills: string[];
  education_levels: string[];
  years_experience: number | null;
  predicted_category: string | null;
  predicted_category_confidence: number | null;
  predicted_model_name: string | null;
  created_at: string;
}

export interface ResumeDetail extends Resume {
  raw_text: string;
}

export interface JobDescription {
  id: UUID;
  title: string | null;
  company: string | null;
  skills: string[];
  education_levels: string[];
  responsibilities: string[];
  created_at: string;
}

export interface JobDescriptionDetail extends JobDescription {
  raw_text: string;
}

export interface CategoryProbability {
  category: string;
  probability: number;
}

export interface Prediction {
  predicted_category: string;
  confidence: number;
  model_name: string;
  top_k: CategoryProbability[];
}

export interface SkillGap {
  matched_skills: string[];
  missing_skills: string[];
  extra_skills: string[];
  skill_overlap_ratio: number;
}

export interface MatchResult {
  match_score: number; // 0-100
  calibrated_probability: number | null; // 0-1, null if calibration model not trained yet
  tfidf_similarity: number;
  embedding_similarity: number;
  skill_gap: SkillGap;
  explanation: Record<string, number>; // SHAP contribution per signal
}

export const APPLICATION_STATUSES = [
  "saved",
  "applied",
  "interviewing",
  "offer",
  "rejected",
  "withdrawn",
] as const;

export type ApplicationStatus = (typeof APPLICATION_STATUSES)[number];

export interface Application {
  id: UUID;
  resume_id: UUID;
  job_id: UUID;
  match_score: number;
  calibrated_probability: number | null;
  matched_skills: string[];
  missing_skills: string[];
  extra_skills: string[];
  status: ApplicationStatus;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface ApplicationList {
  items: Application[];
  total: number;
  limit: number;
  offset: number;
}

export interface SkillFrequency {
  skill: string;
  count: number;
}

export interface ApplicationStatusBreakdown {
  status: string;
  count: number;
}

export interface DashboardStats {
  total_resumes: number;
  total_jobs: number;
  total_applications: number;
  average_match_score: number | null;
  status_breakdown: ApplicationStatusBreakdown[];
  most_common_missing_skills: SkillFrequency[];
  most_common_matched_skills: SkillFrequency[];
}

/** Matches the JSON shape produced by app/core/exceptions.py's handlers. */
export interface ApiErrorPayload {
  error: string;
  message: string;
  details?: Record<string, unknown>;
}
