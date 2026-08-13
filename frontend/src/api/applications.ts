import { api } from "@/api/client";
import type { Application, ApplicationList, ApplicationStatus } from "@/types";

export interface CreateApplicationPayload {
  resume_id: string;
  job_id: string;
  status?: ApplicationStatus;
  notes?: string;
}

export function createApplication(payload: CreateApplicationPayload): Promise<Application> {
  return api.post<Application>("/applications", payload);
}

export function listApplications(args: {
  status?: ApplicationStatus;
  limit?: number;
  offset?: number;
}): Promise<ApplicationList> {
  return api.get<ApplicationList>("/applications", {
    query: { status: args.status, limit: args.limit ?? 50, offset: args.offset ?? 0 },
  });
}

export function updateApplication(
  id: string,
  payload: { status?: ApplicationStatus; notes?: string | null }
): Promise<Application> {
  return api.patch<Application>(`/applications/${id}`, payload);
}

export function deleteApplication(id: string): Promise<void> {
  return api.delete<void>(`/applications/${id}`);
}
