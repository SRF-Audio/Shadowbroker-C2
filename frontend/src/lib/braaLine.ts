import { destinationPoint, relativeGeometry, type Position } from '@/lib/trackKinematics';
import { formatHeading } from '@/lib/trackReadout';
import { formatRange, type UnitSystem } from '@/lib/unitSystem';
import type { BearingReference } from '@/lib/bearingReference';

export const BRAA_LINE_SEGMENTS = 32;

export type BraaLine = {
  coordinates: [number, number][];
  midpoint: [number, number];
  bearingDeg: number;
  magneticBearingDeg: number | null;
  rangeM: number;
  label: string;
};

export function trueToMagnetic(trueDeg: number, declinationDeg: number): number {
  return (((trueDeg - declinationDeg) % 360) + 360) % 360;
}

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

export function formatBraaLabel(
  bearingDeg: number,
  rangeM: number,
  system: UnitSystem,
  reference: BearingReference = 'true',
): string {
  const suffix = reference === 'magnetic' ? 'M' : 'T';
  return `BRG ${formatHeading(bearingDeg)}${suffix} · ${formatRange(rangeM, system, 100)}`;
}

export function buildBraaLine(
  primary: [number, number] | null,
  secondary: [number, number] | null,
  system: UnitSystem,
  reference: BearingReference = 'true',
  declinationDeg: number | null = null,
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
  const magneticBearingDeg =
    declinationDeg === null ? null : trueToMagnetic(bearingDeg, declinationDeg);
  return {
    coordinates,
    midpoint: mid,
    bearingDeg,
    magneticBearingDeg,
    rangeM,
    label:
      reference === 'magnetic' && magneticBearingDeg !== null
      ? formatBraaLabel(magneticBearingDeg, rangeM, system, 'magnetic')
      : formatBraaLabel(bearingDeg, rangeM, system, 'true'),
  };
}
