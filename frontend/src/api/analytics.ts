import { api } from "@/api/client";
import type { DashboardStats } from "@/types";

export function getDashboardStats(): Promise<DashboardStats> {
  return api.get<DashboardStats>("/analytics/dashboard");
}
