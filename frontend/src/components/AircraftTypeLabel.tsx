'use client';

export default function AircraftTypeLabel({
  label,
  articleUrl,
}: {
  label: string;
  articleUrl: string | undefined;
}) {
  if (!articleUrl) {
    return <span className="text-[var(--text-primary)] text-xs font-bold">{label}</span>;
  }
  return (
    <a
      href={articleUrl}
      target="_blank"
      rel="noopener noreferrer"
      title="Wikipedia article for this aircraft type"
      className="text-[var(--text-primary)] text-xs font-bold underline hover:opacity-80 transition-opacity"
    >
      {label}
    </a>
  );
}
