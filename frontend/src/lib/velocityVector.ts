import { knotsToMps, metersToNauticalMiles, projectPosition } from '@/lib/trackKinematics';

export type VectorTrack = {
  position: [number, number];
  speedKnots: number | null;
  headingDeg: number | null;
};

export type VelocityVector = {
  coordinates: [[number, number], [number, number]];
  tip: [number, number];
  distanceNm: number;
  minutes: number;
};

export function buildVelocityVector(
  track: VectorTrack | null,
  minutes: number,
): VelocityVector | null {
  if (!track || !(minutes > 0)) return null;
  const { position, speedKnots, headingDeg } = track;
  if (typeof speedKnots !== 'number' || !Number.isFinite(speedKnots) || speedKnots <= 0) {
    return null;
  }
  if (typeof headingDeg !== 'number' || !Number.isFinite(headingDeg)) return null;
  const speedMps = knotsToMps(speedKnots);
  const end = projectPosition(
    { lon: position[0], lat: position[1], speedMps, headingDeg },
    minutes * 60,
  );
  const tip: [number, number] = [end.lon, end.lat];
  return {
    coordinates: [position, tip],
    tip,
    distanceNm: metersToNauticalMiles(speedMps * minutes * 60),
    minutes,
  };
}
