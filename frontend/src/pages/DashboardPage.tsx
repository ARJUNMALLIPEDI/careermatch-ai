import { useQuery } from "@tanstack/react-query";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Link } from "react-router-dom";

import { getDashboardStats } from "@/api/analytics";
import { ErrorBanner } from "@/components/ErrorBanner";
import { LoadingState } from "@/components/LoadingState";
import { StatCard } from "@/components/StatCard";

export function DashboardPage() {
  const { data, error, isLoading } = useQuery({
    queryKey: ["dashboard-stats"],
    queryFn: getDashboardStats,
  });

  return (
    <div>
      <div className="page-header">
        <h1>Dashboard</h1>
        <p>Overview of analyzed resumes, jobs, and tracked applications.</p>
      </div>

      <ErrorBanner error={error} />
      {isLoading && <LoadingState label="Loading dashboard..." />}

      {data && (
        <>
          <div className="grid grid-4">
            <StatCard label="Resumes analyzed" value={data.total_resumes} />
            <StatCard label="Job descriptions analyzed" value={data.total_jobs} />
            <StatCard label="Applications tracked" value={data.total_applications} />
            <StatCard
              label="Average match score"
              value={data.average_match_score !== null ? Math.round(data.average_match_score) : "—"}
            />
          </div>

          <div className="grid grid-2" style={{ marginTop: 20 }}>
            <div className="card">
              <div className="card-title">Applications by status</div>
              {data.status_breakdown.length === 0 ? (
                <p className="text-muted">
                  No applications tracked yet. <Link to="/analyze">Analyze a resume</Link> to get
                  started.
                </p>
              ) : (
                <ResponsiveContainer width="100%" height={220}>
                  <BarChart data={data.status_breakdown}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--color-border)" />
                    <XAxis dataKey="status" tick={{ fontSize: 12 }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                    <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8 }} />
                    <Bar dataKey="count" fill="var(--color-primary)" radius={4} />
                  </BarChart>
                </ResponsiveContainer>
              )}
            </div>

            <div className="card">
              <div className="card-title">Most common missing skills</div>
              {data.most_common_missing_skills.length === 0 ? (
                <p className="text-muted">No skill-gap data yet.</p>
              ) : (
                <div className="chip-list">
                  {data.most_common_missing_skills.map((item) => (
                    <span key={item.skill} className="chip chip-danger">
                      {item.skill} ({item.count})
                    </span>
                  ))}
                </div>
              )}

              <div className="card-title" style={{ marginTop: 20 }}>
                Most common matched skills
              </div>
              {data.most_common_matched_skills.length === 0 ? (
                <p className="text-muted">No skill-gap data yet.</p>
              ) : (
                <div className="chip-list">
                  {data.most_common_matched_skills.map((item) => (
                    <span key={item.skill} className="chip chip-success">
                      {item.skill} ({item.count})
                    </span>
                  ))}
                </div>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
