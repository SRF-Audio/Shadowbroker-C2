export const EARTH_RADIUS_M = 6371008.8;
export const METERS_PER_NAUTICAL_MILE = 1852;
export const MPS_PER_KNOT = METERS_PER_NAUTICAL_MILE / 3600;

export interface Position {
  lat: number;
  lon: number;
}

export interface TrackInput extends Position {
  speedMps?: number | null;
  headingDeg?: number | null;
}

export interface Track extends Position {
  speedMps: number;
  headingDeg: number;
}

export interface Velocity {
  eastMps: number;
  northMps: number;
}

export interface RelativeGeometry {
  rangeM: number;
  bearingDeg: number;
  reciprocalBearingDeg: number;
  closureRateMps: number;
}

const RAD = Math.PI / 180;

export function nauticalMilesToMeters(nm: number): number {
  return nm * METERS_PER_NAUTICAL_MILE;
}

export function metersToNauticalMiles(m: number): number {
  return m / METERS_PER_NAUTICAL_MILE;
}

export function knotsToMps(kt: number): number {
  return kt * MPS_PER_KNOT;
}

export function mpsToKnots(mps: number): number {
  return mps / MPS_PER_KNOT;
}

export function normalizeBearingDeg(deg: number): number {
  const wrapped = ((deg % 360) + 360) % 360;
  return wrapped === 360 ? 0 : wrapped;
}

export function normalizeTrack(input: TrackInput): Track {
  const speed = input.speedMps;
  const heading = input.headingDeg;
  const moving =
    typeof speed === 'number' &&
    Number.isFinite(speed) &&
    speed > 0 &&
    typeof heading === 'number' &&
    Number.isFinite(heading);
  return {
    lat: input.lat,
    lon: input.lon,
    speedMps: moving ? speed : 0,
    headingDeg: moving ? normalizeBearingDeg(heading) : 0,
  };
}

export function velocityOf(input: TrackInput): Velocity {
  const t = normalizeTrack(input);
  const h = t.headingDeg * RAD;
  return { eastMps: t.speedMps * Math.sin(h), northMps: t.speedMps * Math.cos(h) };
}

export function distanceM(a: Position, b: Position): number {
  const p1 = a.lat * RAD;
  const p2 = b.lat * RAD;
  const dp = p2 - p1;
  const dl = (b.lon - a.lon) * RAD;
  const h = Math.sin(dp / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) ** 2;
  return 2 * EARTH_RADIUS_M * Math.asin(Math.min(1, Math.sqrt(h)));
}

export function initialBearingDeg(from: Position, to: Position): number {
  const p1 = from.lat * RAD;
  const p2 = to.lat * RAD;
  const dl = (to.lon - from.lon) * RAD;
  const y = Math.sin(dl) * Math.cos(p2);
  const x = Math.cos(p1) * Math.sin(p2) - Math.sin(p1) * Math.cos(p2) * Math.cos(dl);
  if (x === 0 && y === 0) return 0;
  return normalizeBearingDeg(Math.atan2(y, x) / RAD);
}

export function destinationPoint(from: Position, bearingDeg: number, distance: number): Position {
  const delta = distance / EARTH_RADIUS_M;
  const theta = bearingDeg * RAD;
  const p1 = from.lat * RAD;
  const sinP2 = Math.sin(p1) * Math.cos(delta) + Math.cos(p1) * Math.sin(delta) * Math.cos(theta);
  const p2 = Math.asin(Math.max(-1, Math.min(1, sinP2)));
  const dl = Math.atan2(
    Math.sin(theta) * Math.sin(delta) * Math.cos(p1),
    Math.cos(delta) - Math.sin(p1) * sinP2,
  );
  const lon = ((from.lon + dl / RAD + 540) % 360) - 180;
  return { lat: p2 / RAD, lon };
}

export function projectPosition(input: TrackInput, seconds: number): Position {
  const t = normalizeTrack(input);
  if (t.speedMps === 0 || seconds === 0) return { lat: t.lat, lon: t.lon };
  return destinationPoint(t, t.headingDeg, t.speedMps * seconds);
}

function alongMps(track: Track, toward: number): number {
  return track.speedMps * Math.cos((track.headingDeg - toward) * RAD);
}

export function relativeGeometry(a: TrackInput, b: TrackInput): RelativeGeometry {
  const ta = normalizeTrack(a);
  const tb = normalizeTrack(b);
  const rangeM = distanceM(ta, tb);
  if (rangeM === 0) {
    return { rangeM: 0, bearingDeg: 0, reciprocalBearingDeg: 0, closureRateMps: 0 };
  }
  const bearingDeg = initialBearingDeg(ta, tb);
  const reciprocalBearingDeg = initialBearingDeg(tb, ta);
  return {
    rangeM,
    bearingDeg,
    reciprocalBearingDeg,
    closureRateMps: alongMps(ta, bearingDeg) + alongMps(tb, reciprocalBearingDeg),
  };
}
