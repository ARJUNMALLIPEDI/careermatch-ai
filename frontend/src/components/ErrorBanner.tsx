import { ApiError } from "@/api/client";

/**
 * Renders a human-readable message from any thrown value. Prefers the
 * backend's ApiError.message (which is the domain exception's message,
 * e.g. "Resume 123 not found." or "Run `make train` to generate...")
 * over a generic fallback, so users see why something failed, not just
 * that it did.
 */
export function ErrorBanner({ error }: { error: unknown }) {
  if (!error) return null;

  const message = error instanceof ApiError ? error.message : "Something went wrong. Please try again.";

  return (
    <div className="banner banner-error" role="alert">
      {message}
    </div>
  );
}
