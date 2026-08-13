import { api } from "@/api/client";
import type { Resume, ResumeDetail } from "@/types";

export function uploadResume(file: File): Promise<ResumeDetail> {
  const form = new FormData();
  form.append("file", file);
  return api.postForm<ResumeDetail>("/resumes", form);
}

export function getResume(id: string): Promise<ResumeDetail> {
  return api.get<ResumeDetail>(`/resumes/${id}`);
}

export function listResumes(limit = 50, offset = 0): Promise<Resume[]> {
  return api.get<Resume[]>("/resumes", { query: { limit, offset } });
}
