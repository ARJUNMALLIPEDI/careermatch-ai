import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

const FEATURE_LABELS: Record<string, string> = {
  tfidf_similarity: "TF-IDF similarity",
  embedding_similarity: "Semantic similarity",
  skill_overlap_ratio: "Skill overlap",
};

interface Props {
  explanation: Record<string, number>;
}

/** SHAP contribution of each of the three compatibility signals toward
 * the calibration model's probability. Positive bars pushed the score
 * up, negative bars pulled it down -- this is what "model explanation"
 * means for CareerMatch AI's compatibility score (see
 * ml/src/match_score.py: SHAP's exact LinearExplainer on a 3-feature
 * model, not an approximation). Renders nothing if the calibration
 * model hasn't been trained yet (`explanation` will be empty). */
export function ExplanationChart({ explanation }: Props) {
  const entries = Object.entries(explanation);
  if (entries.length === 0) {
    return (
      <p className="text-muted" style={{ fontSize: 13 }}>
        No explanation available yet -- the compatibility calibration model hasn't been trained
        (run <code>make train-match</code>). The match score above is still fully computed from
        the rule-based signals, just without a SHAP breakdown.
      </p>
    );
  }

  const data = entries
    .map(([key, value]) => ({
      name: FEATURE_LABELS[key] ?? key,
      value: Number(value.toFixed(4)),
    }))
    .sort((a, b) => Math.abs(b.value) - Math.abs(a.value));

  return (
    <ResponsiveContainer width="100%" height={160}>
      <BarChart data={data} layout="vertical" margin={{ left: 24, right: 24 }}>
        <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="var(--color-border)" />
        <XAxis type="number" tick={{ fontSize: 12 }} />
        <YAxis type="category" dataKey="name" width={140} tick={{ fontSize: 12 }} />
        <Tooltip
          formatter={(value: number) => [value.toFixed(3), "SHAP contribution"]}
          contentStyle={{ fontSize: 12, borderRadius: 8 }}
        />
        <Bar dataKey="value" radius={4}>
          {data.map((entry) => (
            <Cell key={entry.name} fill={entry.value >= 0 ? "#1b8a5a" : "#c8362f"} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}
