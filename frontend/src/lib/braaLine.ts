import {
  destinationPoint,
  knotsToMps,
  mpsToKnots,
  relativeGeometry,
  type Position,
  type TrackInput,
} from '@/lib/trackKinematics';
import { formatFlightLevel, formatHeading } from '@/lib/trackReadout';
import { formatRange, formatSpeed, type UnitSystem } from '@/lib/unitSystem';
import type { BearingReference } from '@/lib/bearingReference';

export const BRAA_LINE_SEGMENTS = 32;

export type BraaMotion = {
  speedKnots: number | null;
  headingDeg: number | null;
  altitudeMeters?: number | null;
};

export type BraaMotions = {
  primary?: BraaMotion | null;
  secondary?: BraaMotion | null;
};

export type BraaLine = {
  coordinates: [number, number][];
  midpoint: [number, number];
  bearingDeg: number;
  magneticBearingDeg: number | null;
  rangeM: number;
  closureKnots: number | null;
  targetAltitudeMeters: number | null;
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

function finite(value: unknown): value is number {
  return typeof value === 'number' && Number.isFinite(value);
}

function trackInput(position: Position, motion: BraaMotion | null | undefined): TrackInput | null {
  if (!motion || !finite(motion.speedKnots) || motion.speedKnots < 0) return null;
  if (motion.speedKnots > 0 && !finite(motion.headingDeg)) return null;
  return {
    ...position,
    speedMps: knotsToMps(motion.speedKnots),
    headingDeg: motion.headingDeg,
  };
}

export function formatClosure(knots: number, system: UnitSystem): string {
  const magnitude = formatSpeed(Math.abs(knots), system);
  return `${knots < 0 ? '-' : '+'}${magnitude}`;
}

export function formatBraaLabel(
  bearingDeg: number,
  rangeM: number,
  system: UnitSystem,
  reference: BearingReference = 'true',
  closureKnots: number | null = null,
  targetAltitudeMeters: number | null = null,
): string {
  const suffix = reference === 'magnetic' ? 'M' : 'T';
  const parts = [`BRG ${formatHeading(bearingDeg)}${suffix}`, formatRange(rangeM, system, 100)];
  if (closureKnots !== null) parts.push(`CLO ${formatClosure(closureKnots, system)}`);
  if (targetAltitudeMeters !== null) parts.push(`FL${formatFlightLevel(targetAltitudeMeters)}`);
  return parts.join(' · ');
}

export function buildBraaLine(
  primary: [number, number] | null,
  secondary: [number, number] | null,
  system: UnitSystem,
  reference: BearingReference = 'true',
  declinationDeg: number | null = null,
  motions: BraaMotions = {},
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
  const fromTrack = trackInput(from, motions.primary);
  const toTrack = trackInput(to, motions.secondary);
  const closureKnots =
    fromTrack && toTrack ? mpsToKnots(relativeGeometry(fromTrack, toTrack).closureRateMps) : null;
  const altitude = motions.secondary?.altitudeMeters;
  const targetAltitudeMeters = finite(altitude) ? altitude : null;
  const useMagnetic = reference === 'magnetic' && magneticBearingDeg !== null;
  return {
    coordinates,
    midpoint: mid,
    bearingDeg,
    magneticBearingDeg,
    rangeM,
    closureKnots,
    targetAltitudeMeters,
    label: formatBraaLabel(
      useMagnetic ? magneticBearingDeg : bearingDeg,
      rangeM,
      system,
      useMagnetic ? 'magnetic' : 'true',
      closureKnots,
      targetAltitudeMeters,
    ),
  };
}
