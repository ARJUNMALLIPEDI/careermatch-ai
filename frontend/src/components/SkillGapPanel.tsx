import type { SkillGap } from "@/types";

function SkillChipRow({ skills, variant }: { skills: string[]; variant: "success" | "danger" | "neutral" }) {
  if (skills.length === 0) {
    return <p className="text-muted" style={{ fontSize: 13 }}>None</p>;
  }
  return (
    <div className="chip-list">
      {skills.map((skill) => (
        <span key={skill} className={`chip chip-${variant}`}>
          {skill}
        </span>
      ))}
    </div>
  );
}

export function SkillGapPanel({ skillGap }: { skillGap: SkillGap }) {
  return (
    <div className="grid grid-3">
      <div>
        <div className="card-title" style={{ marginBottom: 10 }}>
          Matched ({skillGap.matched_skills.length})
        </div>
        <SkillChipRow skills={skillGap.matched_skills} variant="success" />
      </div>
      <div>
        <div className="card-title" style={{ marginBottom: 10 }}>
          Missing ({skillGap.missing_skills.length})
        </div>
        <SkillChipRow skills={skillGap.missing_skills} variant="danger" />
      </div>
      <div>
        <div className="card-title" style={{ marginBottom: 10 }}>
          Extra on resume ({skillGap.extra_skills.length})
        </div>
        <SkillChipRow skills={skillGap.extra_skills} variant="neutral" />
      </div>
    </div>
  );
}
