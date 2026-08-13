import { api } from "@/api/client";
import type { MatchResult, Prediction } from "@/types";

export function predictCategory(args: { resumeId?: string; resumeText?: string }): Promise<Prediction> {
  return api.post<Prediction>("/predict", {
    resume_id: args.resumeId,
    resume_text: args.resumeText,
  });
}

export function computeMatch(resumeId: string, jobId: string): Promise<MatchResult> {
  return api.post<MatchResult>("/matches", { resume_id: resumeId, job_id: jobId });
}
