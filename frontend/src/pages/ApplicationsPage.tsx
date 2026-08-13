import { useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { listApplications } from "@/api/applications";
import { ApplicationsTable } from "@/components/ApplicationsTable";
import { ErrorBanner } from "@/components/ErrorBanner";
import { LoadingState } from "@/components/LoadingState";
import { APPLICATION_STATUSES, type ApplicationStatus } from "@/types";

export function ApplicationsPage() {
  const [statusFilter, setStatusFilter] = useState<ApplicationStatus | "all">("all");

  const { data, error, isLoading } = useQuery({
    queryKey: ["applications", statusFilter],
    queryFn: () => listApplications({ status: statusFilter === "all" ? undefined : statusFilter }),
  });

  return (
    <div>
      <div className="page-header">
        <h1>Applications</h1>
        <p>Every resume/job pairing you've tracked, with its match score and status.</p>
      </div>

      <div className="card">
        <div className="card-title">
          {data ? `${data.total} application${data.total === 1 ? "" : "s"}` : "Applications"}
          <select
            aria-label="Filter by status"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value as ApplicationStatus | "all")}
            style={{ width: "auto" }}
          >
            <option value="all">All statuses</option>
            {APPLICATION_STATUSES.map((status) => (
              <option key={status} value={status}>
                {status}
              </option>
            ))}
          </select>
        </div>

        <ErrorBanner error={error} />
        {isLoading && <LoadingState label="Loading applications..." />}
        {data && <ApplicationsTable applications={data.items} />}
      </div>
    </div>
  );
}
