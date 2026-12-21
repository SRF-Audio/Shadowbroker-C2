'use client';

import ExternalImage from '@/components/ExternalImage';
import { useAircraftPhoto } from '@/hooks/useAircraftPhoto';

export default function AircraftPhoto({
  icao24,
  label,
  accent = 'hover:border-cyan-500/50',
  maxH = 'max-h-36',
}: {
  icao24: string | undefined;
  label: string;
  accent?: string;
  maxH?: string;
}) {
  const { photo, loading } = useAircraftPhoto(icao24);
  if (loading) return <div className="w-full h-24 bg-[var(--bg-tertiary)]/60" />;
  if (!photo) return null;
  return (
    <div className="border-b border-[var(--border-primary)] pb-2">
      <a href={photo.pageUrl} target="_blank" rel="noopener noreferrer" className="block">
        <ExternalImage
          src={photo.imageUrl}
          alt={label}
          className={`w-full h-auto ${maxH} object-cover border border-[var(--border-primary)]/50 ${accent} transition-colors`}
          style={{ imageRendering: 'auto' }}
        />
      </a>
      <a
        href={photo.pageUrl}
        target="_blank"
        rel="noopener noreferrer"
        className="text-[10px] text-[var(--text-muted)] hover:opacity-80 underline mt-1 inline-block"
      >
        Photo {photo.photographer ? `by ${photo.photographer} ` : ''}/ Planespotters.net
      </a>
    </div>
  );
}
