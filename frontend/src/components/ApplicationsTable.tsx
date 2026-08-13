import { useMutation, useQueryClient } from "@tanstack/react-query";

import { deleteApplication, updateApplication } from "@/api/applications";
import { StatusBadge } from "@/components/StatusBadge";
import { APPLICATION_STATUSES, type Application, type ApplicationStatus } from "@/types";

function shortId(id: string): string {
  return id.slice(0, 8);
}

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
}

// NOTE: ApplicationResponse only carries resume_id/job_id, not the
// underlying filename/title -- showing those here would mean an N+1
// fetch per row. Left as short IDs for this milestone; a natural
// backend follow-up is nesting resume/job summaries directly in
// ApplicationResponse so the frontend doesn't have to choose between
// N+1 requests and a dedicated join endpoint.
export function ApplicationsTable({ applications }: { applications: Application[] }) {
  const queryClient = useQueryClient();

  const statusMutation = useMutation({
    mutationFn: ({ id, status }: { id: string; status: ApplicationStatus }) =>
      updateApplication(id, { status }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["applications"] }),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => deleteApplication(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["applications"] }),
  });

  if (applications.length === 0) {
    return (
      <p className="text-muted">
        No tracked applications yet. Go to <strong>Analyze</strong>, compute a match, and click
        "Track this application".
      </p>
    );
  }

  return (
    <table>
      <thead>
        <tr>
          <th>Resume</th>
          <th>Job</th>
          <th>Match score</th>
          <th>Status</th>
          <th>Tracked</th>
          <th aria-label="Actions" />
        </tr>
      </thead>
      <tbody>
        {applications.map((app) => (
          <tr key={app.id}>
            <td>
              <code>{shortId(app.resume_id)}</code>
            </td>
            <td>
              <code>{shortId(app.job_id)}</code>
            </td>
            <td>{Math.round(app.match_score)} / 100</td>
            <td>
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <StatusBadge status={app.status} />
                <select
                  aria-label="Update status"
                  value={app.status}
                  disabled={statusMutation.isPending}
                  onChange={(e) =>
                    statusMutation.mutate({ id: app.id, status: e.target.value as ApplicationStatus })
                  }
                  style={{ width: "auto", fontSize: 12, padding: "4px 6px" }}
                >
                  {APPLICATION_STATUSES.map((status) => (
                    <option key={status} value={status}>
                      {status}
                    </option>
                  ))}
                </select>
              </div>
            </td>
            <td className="text-muted">{formatDate(app.created_at)}</td>
            <td>
              <button
                type="button"
                className="btn btn-ghost"
                disabled={deleteMutation.isPending}
                onClick={() => deleteMutation.mutate(app.id)}
              >
                Remove
              </button>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
