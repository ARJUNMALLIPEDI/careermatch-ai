import { api } from "@/api/client";
import type { JobDescription, JobDescriptionDetail } from "@/types";

export interface CreateJobPayload {
  title?: string;
  company?: string;
  text: string;
}

export function createJob(payload: CreateJobPayload): Promise<JobDescriptionDetail> {
  return api.post<JobDescriptionDetail>("/jobs", payload);
}

export function getJob(id: string): Promise<JobDescriptionDetail> {
  return api.get<JobDescriptionDetail>(`/jobs/${id}`);
}

export function listJobs(limit = 50, offset = 0): Promise<JobDescription[]> {
  return api.get<JobDescription[]>("/jobs", { query: { limit, offset } });
}
