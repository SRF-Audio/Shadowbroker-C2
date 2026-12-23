import { METERS_PER_FOOT, METERS_PER_NM, formatRange, type UnitSystem } from '@/lib/unitSystem';

export type TrackReadout = {
  lng: number;
  lat: number;
  heading: number | null;
  speedKnots: number | null;
  altitudeMeters: number | null;
};

type ReadoutSource = {
  true_track?: number | null;
  cog?: number | null;
  heading?: number | null;
  speed_knots?: number | null;
  sog?: number | null;
  alt?: number | null;
};

function finite(value: unknown): value is number {
  return typeof value === 'number' && Number.isFinite(value);
}

export function formatHeading(degrees: number | null): string {
  if (!finite(degrees)) return '---';
  const rounded = Math.round(((degrees % 360) + 360) % 360);
  return String(rounded === 0 ? 360 : rounded).padStart(3, '0');
}

export function formatFlightLevel(altitudeMeters: number | null): string {
  if (!finite(altitudeMeters)) return '---';
  const level = Math.max(0, Math.round(altitudeMeters / METERS_PER_FOOT / 100));
  return String(level).padStart(3, '0');
}

export function formatVectorTip(distanceNm: number, minutes: number, system: UnitSystem): string {
  return `${minutes} min · ${formatRange(distanceNm * METERS_PER_NM, system, 100)}`;
}

export function buildTrackReadout(
  entity: ReadoutSource | null,
  coords: [number, number] | null,
  hasAltitude: boolean,
): TrackReadout | null {
  if (!entity || !coords) return null;
  const heading = [entity.true_track, entity.cog, entity.heading].find(finite) ?? null;
  const speedKnots = [entity.speed_knots, entity.sog].find(finite) ?? null;
  const altitudeMeters = hasAltitude && finite(entity.alt) ? entity.alt : null;
  if (heading === null && speedKnots === null && altitudeMeters === null) return null;
  return { lng: coords[0], lat: coords[1], heading, speedKnots, altitudeMeters };
}
