import { api } from "@/api/client";

export interface HealthStatus {
  status: string;
  model_available: boolean;
}

export function getHealth(): Promise<HealthStatus> {
  return api.get<HealthStatus>("/health");
}
