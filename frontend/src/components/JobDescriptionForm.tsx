import { useMutation } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";

import { createJob } from "@/api/jobs";
import { ErrorBanner } from "@/components/ErrorBanner";
import type { JobDescriptionDetail } from "@/types";

const MIN_LENGTH = 50;

export function JobDescriptionForm({ onCreated }: { onCreated: (job: JobDescriptionDetail) => void }) {
  const [title, setTitle] = useState("");
  const [company, setCompany] = useState("");
  const [text, setText] = useState("");

  const mutation = useMutation({
    mutationFn: createJob,
    onSuccess: onCreated,
  });

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    mutation.mutate({
      title: title.trim() || undefined,
      company: company.trim() || undefined,
      text,
    });
  }

  const tooShort = text.trim().length > 0 && text.trim().length < MIN_LENGTH;

  return (
    <form onSubmit={handleSubmit}>
      <div className="grid grid-2">
        <div className="field">
          <label htmlFor="job-title">Job title (optional)</label>
          <input
            id="job-title"
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Senior Backend Engineer"
          />
        </div>
        <div className="field">
          <label htmlFor="job-company">Company (optional)</label>
          <input
            id="job-company"
            type="text"
            value={company}
            onChange={(e) => setCompany(e.target.value)}
            placeholder="Acme Corp"
          />
        </div>
      </div>

      <div className="field">
        <label htmlFor="job-text">Job description</label>
        <textarea
          id="job-text"
          rows={10}
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Paste the full job description here..."
        />
        {tooShort && (
          <p className="text-muted" style={{ fontSize: 12, marginTop: 4 }}>
            At least {MIN_LENGTH} characters needed ({text.trim().length} so far).
          </p>
        )}
      </div>

      <ErrorBanner error={mutation.error} />

      {mutation.data ? (
        <div className="banner banner-info">
          Parsed <strong>{mutation.data.skills.length}</strong> skills and{" "}
          <strong>{mutation.data.responsibilities.length}</strong> responsibility lines from this
          job description.
        </div>
      ) : (
        <button
          type="submit"
          className="btn btn-primary"
          disabled={text.trim().length < MIN_LENGTH || mutation.isPending}
        >
          {mutation.isPending ? "Analyzing..." : "Analyze job description"}
        </button>
      )}
    </form>
  );
}
