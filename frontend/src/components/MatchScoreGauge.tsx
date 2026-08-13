interface Props {
  score: number; // 0-100
  calibratedProbability: number | null;
}

function scoreColor(score: number): string {
  if (score >= 70) return "var(--color-success)";
  if (score >= 40) return "var(--color-warning)";
  return "var(--color-danger)";
}

function scoreLabel(score: number): string {
  if (score >= 70) return "Strong match";
  if (score >= 40) return "Partial match";
  return "Weak match";
}

/** The single most prominent element on the Analyze page: a large
 * circular gauge for the deterministic 0-100 match_score, with the
 * learned calibration model's probability shown as a secondary figure
 * underneath (when available) rather than conflated into one number --
 * see ml/src/match_score.py's docstring for why the two are kept
 * separate. */
export function MatchScoreGauge({ score, calibratedProbability }: Props) {
  const radius = 64;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference * (1 - score / 100);
  const color = scoreColor(score);

  return (
    <div style={{ display: "flex", alignItems: "center", gap: 28 }}>
      <svg width={160} height={160} viewBox="0 0 160 160">
        <circle cx={80} cy={80} r={radius} fill="none" stroke="var(--color-border)" strokeWidth={14} />
        <circle
          cx={80}
          cy={80}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth={14}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          transform="rotate(-90 80 80)"
          style={{ transition: "stroke-dashoffset 0.6s ease" }}
        />
        <text x={80} y={76} textAnchor="middle" fontSize={30} fontWeight={700} fill="var(--color-text)">
          {Math.round(score)}
        </text>
        <text x={80} y={98} textAnchor="middle" fontSize={12} fill="var(--color-text-muted)">
          / 100
        </text>
      </svg>

      <div>
        <div style={{ fontSize: 16, fontWeight: 600, color }}>{scoreLabel(score)}</div>
        <p className="text-muted" style={{ marginTop: 4, maxWidth: 260 }}>
          Weighted combination of text similarity and skill overlap between the resume and job
          description.
        </p>
        {calibratedProbability !== null && (
          <p style={{ marginTop: 10, fontSize: 13 }}>
            Calibration model estimate:{" "}
            <strong>{Math.round(calibratedProbability * 100)}%</strong>
            <span className="text-muted"> (illustrative -- see model docs)</span>
          </p>
        )}
      </div>
    </div>
  );
}
