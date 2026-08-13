import { useMutation } from "@tanstack/react-query";
import { useState } from "react";

import { createApplication } from "@/api/applications";
import { computeMatch } from "@/api/matches";
import { ErrorBanner } from "@/components/ErrorBanner";
import { ExplanationChart } from "@/components/ExplanationChart";
import { JobDescriptionForm } from "@/components/JobDescriptionForm";
import { MatchScoreGauge } from "@/components/MatchScoreGauge";
import { ResumeUpload } from "@/components/ResumeUpload";
import { SkillGapPanel } from "@/components/SkillGapPanel";
import type { JobDescriptionDetail, MatchResult, ResumeDetail } from "@/types";

export function AnalyzePage() {
  const [resume, setResume] = useState<ResumeDetail | null>(null);
  const [job, setJob] = useState<JobDescriptionDetail | null>(null);
  const [match, setMatch] = useState<MatchResult | null>(null);

  const matchMutation = useMutation({
    mutationFn: () => computeMatch(resume!.id, job!.id),
    onSuccess: setMatch,
  });

  const trackMutation = useMutation({
    mutationFn: () => createApplication({ resume_id: resume!.id, job_id: job!.id }),
  });

  const canCompute = Boolean(resume && job);

  return (
    <div>
      <div className="page-header">
        <h1>Analyze</h1>
        <p>Upload a resume and a job description to get a match score, skill gap, and explanation.</p>
      </div>

      <div className="grid grid-2">
        <div className="card">
          <div className="card-title">
            1. Resume
            {resume && <span className="chip chip-success">Uploaded</span>}
          </div>
          <ResumeUpload
            onUploaded={(r) => {
              setResume(r);
              setMatch(null);
            }}
          />
        </div>

        <div className="card">
          <div className="card-title">
            2. Job description
            {job && <span className="chip chip-success">Analyzed</span>}
          </div>
          <JobDescriptionForm
            onCreated={(j) => {
              setJob(j);
              setMatch(null);
            }}
          />
        </div>
      </div>

      <div className="card">
        <div className="card-title">3. Compatibility</div>

        {!canCompute && (
          <p className="text-muted">Upload a resume and analyze a job description to continue.</p>
        )}

        {canCompute && !match && (
          <>
            <ErrorBanner error={matchMutation.error} />
            <button
              type="button"
              className="btn btn-primary"
              disabled={matchMutation.isPending}
              onClick={() => matchMutation.mutate()}
            >
              {matchMutation.isPending ? "Computing match..." : "Compute match score"}
            </button>
          </>
        )}

        {match && (
          <div>
            <MatchScoreGauge score={match.match_score} calibratedProbability={match.calibrated_probability} />

            <h3 style={{ marginTop: 28, marginBottom: 12, fontSize: 15 }}>Skill gap</h3>
            <SkillGapPanel skillGap={match.skill_gap} />

            <h3 style={{ marginTop: 28, marginBottom: 12, fontSize: 15 }}>
              Why this score (SHAP explanation)
            </h3>
            <ExplanationChart explanation={match.explanation} />

            <div style={{ marginTop: 24, display: "flex", alignItems: "center", gap: 12 }}>
              <ErrorBanner error={trackMutation.error} />
              {trackMutation.isSuccess ? (
                <span className="banner banner-info" style={{ marginBottom: 0 }}>
                  Application tracked -- view it on the Applications page.
                </span>
              ) : (
                <button
                  type="button"
                  className="btn btn-primary"
                  disabled={trackMutation.isPending}
                  onClick={() => trackMutation.mutate()}
                >
                  {trackMutation.isPending ? "Saving..." : "Track this application"}
                </button>
              )}
              <button type="button" className="btn btn-secondary" onClick={() => setMatch(null)}>
                Recompute
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
