import { useMutation } from "@tanstack/react-query";
import { useRef, useState, type ChangeEvent } from "react";

import { uploadResume } from "@/api/resumes";
import { ErrorBanner } from "@/components/ErrorBanner";
import type { ResumeDetail } from "@/types";

const MAX_SIZE_MB = 5;

export function ResumeUpload({ onUploaded }: { onUploaded: (resume: ResumeDetail) => void }) {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [validationError, setValidationError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const mutation = useMutation({
    mutationFn: uploadResume,
    onSuccess: onUploaded,
  });

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0] ?? null;
    setValidationError(null);
    mutation.reset();

    if (!file) {
      setSelectedFile(null);
      return;
    }
    if (file.type !== "application/pdf") {
      setValidationError("Only PDF files are supported.");
      setSelectedFile(null);
      return;
    }
    if (file.size > MAX_SIZE_MB * 1024 * 1024) {
      setValidationError(`File exceeds the ${MAX_SIZE_MB}MB limit.`);
      setSelectedFile(null);
      return;
    }
    setSelectedFile(file);
  }

  function handleUpload() {
    if (selectedFile) {
      mutation.mutate(selectedFile);
    }
  }

  return (
    <div>
      <div className="field">
        <label htmlFor="resume-file">Resume (PDF)</label>
        <input
          id="resume-file"
          ref={inputRef}
          type="file"
          accept="application/pdf"
          onChange={handleFileChange}
        />
      </div>

      {validationError && <div className="banner banner-error">{validationError}</div>}
      <ErrorBanner error={mutation.error} />

      {mutation.data ? (
        <div className="banner banner-info">
          Uploaded <strong>{mutation.data.filename}</strong> -- {mutation.data.skills.length} skills
          detected
          {mutation.data.predicted_category && (
            <>
              , predicted category: <strong>{mutation.data.predicted_category}</strong>
            </>
          )}
          .
        </div>
      ) : (
        <button
          type="button"
          className="btn btn-primary"
          disabled={!selectedFile || mutation.isPending}
          onClick={handleUpload}
        >
          {mutation.isPending ? "Uploading..." : "Upload resume"}
        </button>
      )}
    </div>
  );
}
