export function LoadingState({ label = "Loading..." }: { label?: string }) {
  return (
    <div className="text-muted" role="status" aria-live="polite">
      {label}
    </div>
  );
}

export function SkeletonBlock({ height = 20, width = "100%" }: { height?: number; width?: string | number }) {
  return <div className="skeleton" style={{ height, width }} />;
}
