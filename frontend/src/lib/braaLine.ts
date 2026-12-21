import { destinationPoint, relativeGeometry, type Position } from '@/lib/trackKinematics';
import { formatHeading } from '@/lib/trackReadout';
import { formatRange, type UnitSystem } from '@/lib/unitSystem';

export const BRAA_LINE_SEGMENTS = 32;

export type BraaLine = {
  coordinates: [number, number][];
  midpoint: [number, number];
  bearingDeg: number;
  rangeM: number;
  label: string;
};

function unwrapLongitudes(points: Position[]): [number, number][] {
  const out: [number, number][] = [];
  for (const point of points) {
    let lon = point.lon;
    if (out.length) {
      const prev = out[out.length - 1][0];
      while (lon - prev > 180) lon -= 360;
      while (lon - prev < -180) lon += 360;
    }
    out.push([lon, point.lat]);
  }
  return out;
}

export function formatBraaLabel(bearingDeg: number, rangeM: number, system: UnitSystem): string {
  return `BRG ${formatHeading(bearingDeg)} · ${formatRange(rangeM, system, 100)}`;
}

export function buildBraaLine(
  primary: [number, number] | null,
  secondary: [number, number] | null,
  system: UnitSystem,
): BraaLine | null {
  if (!primary || !secondary) return null;
  const from = { lon: primary[0], lat: primary[1] };
  const to = { lon: secondary[0], lat: secondary[1] };
  const { rangeM, bearingDeg } = relativeGeometry(from, to);
  if (rangeM === 0) return null;
  const points: Position[] = [from];
  for (let i = 1; i < BRAA_LINE_SEGMENTS; i += 1) {
    points.push(destinationPoint(from, bearingDeg, (rangeM * i) / BRAA_LINE_SEGMENTS));
  }
  points.push(to);
  const coordinates = unwrapLongitudes(points);
  const mid = coordinates[BRAA_LINE_SEGMENTS / 2];
  return {
    coordinates,
    midpoint: mid,
    bearingDeg,
    rangeM,
    label: formatBraaLabel(bearingDeg, rangeM, system),
  };
}
