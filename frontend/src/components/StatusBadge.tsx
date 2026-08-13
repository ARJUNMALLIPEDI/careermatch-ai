import type { ApplicationStatus } from "@/types";

const STYLES: Record<ApplicationStatus, string> = {
  saved: "chip-neutral",
  applied: "chip-neutral",
  interviewing: "chip-neutral",
  offer: "chip-success",
  rejected: "chip-danger",
  withdrawn: "chip-danger",
};

const LABELS: Record<ApplicationStatus, string> = {
  saved: "Saved",
  applied: "Applied",
  interviewing: "Interviewing",
  offer: "Offer",
  rejected: "Rejected",
  withdrawn: "Withdrawn",
};

export function StatusBadge({ status }: { status: ApplicationStatus }) {
  return <span className={`chip ${STYLES[status]}`}>{LABELS[status]}</span>;
}
