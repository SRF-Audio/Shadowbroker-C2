import { describe, expect, it } from 'vitest';
import {
  EARTH_RADIUS_M,
  destinationPoint,
  distanceM,
  initialBearingDeg,
  knotsToMps,
  metersToNauticalMiles,
  mpsToKnots,
  nauticalMilesToMeters,
  normalizeBearingDeg,
  normalizeTrack,
  projectPosition,
  relativeGeometry,
  velocityOf,
} from '@/lib/trackKinematics';

const quarterCircle = (Math.PI / 2) * EARTH_RADIUS_M;

describe('unit edges', () => {
  it('converts knots and nautical miles to SI and back', () => {
    expect(knotsToMps(1)).toBeCloseTo(0.514444, 6);
    expect(mpsToKnots(knotsToMps(250))).toBeCloseTo(250, 9);
    expect(nauticalMilesToMeters(1)).toBe(1852);
    expect(metersToNauticalMiles(18520)).toBe(10);
  });
});

describe('bearing normalisation', () => {
  it('wraps into [0, 360)', () => {
    expect(normalizeBearingDeg(-90)).toBe(270);
    expect(normalizeBearingDeg(360)).toBe(0);
    expect(normalizeBearingDeg(725)).toBe(5);
    expect(normalizeBearingDeg(-0.0000000001)).toBeLessThan(360);
  });
});

describe('geodesic distance and bearing', () => {
  it('measures a quarter of the equator and a pole to equator arc', () => {
    expect(distanceM({ lat: 0, lon: 0 }, { lat: 0, lon: 90 })).toBeCloseTo(quarterCircle, 3);
    expect(distanceM({ lat: 90, lon: 0 }, { lat: 0, lon: 0 })).toBeCloseTo(quarterCircle, 3);
  });

  it('is zero for identical points and symmetric', () => {
    const a = { lat: 52.08, lon: 4.31 };
    const b = { lat: 51.47, lon: -0.45 };
    expect(distanceM(a, a)).toBe(0);
    expect(distanceM(a, b)).toBeCloseTo(distanceM(b, a), 6);
  });

  it('matches the known Amsterdam to London Heathrow distance', () => {
    const ams = { lat: 52.3086, lon: 4.7639 };
    const lhr = { lat: 51.47, lon: -0.4543 };
    expect(distanceM(ams, lhr) / 1000).toBeGreaterThan(360);
    expect(distanceM(ams, lhr) / 1000).toBeLessThan(375);
  });

  it('returns cardinal bearings', () => {
    const o = { lat: 0, lon: 0 };
    expect(initialBearingDeg(o, { lat: 1, lon: 0 })).toBeCloseTo(0, 9);
    expect(initialBearingDeg(o, { lat: 0, lon: 1 })).toBeCloseTo(90, 9);
    expect(initialBearingDeg(o, { lat: -1, lon: 0 })).toBeCloseTo(180, 9);
    expect(initialBearingDeg(o, { lat: 0, lon: -1 })).toBeCloseTo(270, 9);
    expect(initialBearingDeg(o, o)).toBe(0);
  });

  it('bends east along a great circle in the northern hemisphere', () => {
    const from = { lat: 50, lon: 0 };
    const to = { lat: 50, lon: 60 };
    expect(initialBearingDeg(from, to)).toBeLessThan(90);
    expect(initialBearingDeg(to, from)).toBeGreaterThan(270);
  });
});

describe('destination point', () => {
  it('travels a quarter of the equator east', () => {
    const p = destinationPoint({ lat: 0, lon: 0 }, 90, quarterCircle);
    expect(p.lat).toBeCloseTo(0, 9);
    expect(p.lon).toBeCloseTo(90, 9);
  });

  it('round trips with distance and bearing', () => {
    const from = { lat: 52.08, lon: 4.31 };
    const to = destinationPoint(from, 37, 250000);
    expect(distanceM(from, to)).toBeCloseTo(250000, 3);
    expect(initialBearingDeg(from, to)).toBeCloseTo(37, 6);
  });

  it('wraps across the antimeridian', () => {
    const p = destinationPoint({ lat: 0, lon: 179.5 }, 90, 111195);
    expect(p.lon).toBeLessThan(-179);
    expect(p.lon).toBeGreaterThan(-180);
  });

  it('passes over the pole', () => {
    const p = destinationPoint({ lat: 89, lon: 10 }, 0, 222390.16);
    expect(p.lat).toBeCloseTo(89, 3);
    expect(Math.abs(p.lon - 10)).toBeCloseTo(180, 3);
  });
});

describe('stationary and malformed tracks', () => {
  it('treats missing, zero, negative and non-finite speed as zero velocity', () => {
    for (const speedMps of [undefined, null, 0, -5, Number.NaN, Infinity]) {
      const t = normalizeTrack({ lat: 1, lon: 2, speedMps, headingDeg: 90 });
      expect(t.speedMps).toBe(0);
      expect(velocityOf({ lat: 1, lon: 2, speedMps, headingDeg: 90 })).toEqual({
        eastMps: 0,
        northMps: 0,
      });
    }
  });

  it('treats a moving track with no heading as zero velocity', () => {
    expect(normalizeTrack({ lat: 1, lon: 2, speedMps: 100, headingDeg: null }).speedMps).toBe(0);
    expect(normalizeTrack({ lat: 1, lon: 2, speedMps: 100 }).speedMps).toBe(0);
  });

  it('does not move a stationary track when projected', () => {
    expect(projectPosition({ lat: 10, lon: 20 }, 3600)).toEqual({ lat: 10, lon: 20 });
  });
});

describe('velocity and projection', () => {
  it('resolves heading into east and north components', () => {
    const v = velocityOf({ lat: 0, lon: 0, speedMps: 100, headingDeg: 90 });
    expect(v.eastMps).toBeCloseTo(100, 9);
    expect(v.northMps).toBeCloseTo(0, 9);
    const w = velocityOf({ lat: 0, lon: 0, speedMps: 100, headingDeg: 0 });
    expect(w.northMps).toBeCloseTo(100, 9);
    expect(w.eastMps).toBeCloseTo(0, 9);
  });

  it('projects forward by speed times time and behind with negative time', () => {
    const start = { lat: 52, lon: 4, speedMps: knotsToMps(450), headingDeg: 300 };
    const ahead = projectPosition(start, 600);
    expect(distanceM(start, ahead)).toBeCloseTo(knotsToMps(450) * 600, 3);
    expect(initialBearingDeg(start, ahead)).toBeCloseTo(300, 6);
    const behind = projectPosition(start, -600);
    expect(distanceM(start, behind)).toBeCloseTo(knotsToMps(450) * 600, 3);
    expect(initialBearingDeg(start, behind)).toBeCloseTo(120, 6);
  });

  it('returns the same position at zero seconds', () => {
    expect(projectPosition({ lat: 5, lon: 6, speedMps: 50, headingDeg: 10 }, 0)).toEqual({
      lat: 5,
      lon: 6,
    });
  });
});

describe('relative geometry', () => {
  const a = { lat: 0, lon: 0 };

  it('reports range and reciprocal bearings between two stationary tracks', () => {
    const g = relativeGeometry(a, { lat: 0, lon: 1 });
    expect(g.rangeM).toBeCloseTo(distanceM(a, { lat: 0, lon: 1 }), 6);
    expect(g.bearingDeg).toBeCloseTo(90, 9);
    expect(g.reciprocalBearingDeg).toBeCloseTo(270, 9);
    expect(g.closureRateMps).toBe(0);
  });

  it('adds closure for a head-on pair', () => {
    const g = relativeGeometry(
      { lat: 0, lon: 0, speedMps: 100, headingDeg: 90 },
      { lat: 0, lon: 1, speedMps: 150, headingDeg: 270 },
    );
    expect(g.closureRateMps).toBeCloseTo(250, 6);
  });

  it('is negative for a diverging pair and equal to speed difference in a tail chase', () => {
    const diverging = relativeGeometry(
      { lat: 0, lon: 0, speedMps: 100, headingDeg: 270 },
      { lat: 0, lon: 1, speedMps: 100, headingDeg: 90 },
    );
    expect(diverging.closureRateMps).toBeCloseTo(-200, 6);
    const chase = relativeGeometry(
      { lat: 0, lon: 0, speedMps: 200, headingDeg: 90 },
      { lat: 0, lon: 1, speedMps: 150, headingDeg: 90 },
    );
    expect(chase.closureRateMps).toBeCloseTo(50, 6);
  });

  it('is zero for a perpendicular crossing at the instant of the sample', () => {
    const g = relativeGeometry(
      { lat: 0, lon: 0, speedMps: 100, headingDeg: 0 },
      { lat: 0, lon: 1, speedMps: 100, headingDeg: 0 },
    );
    expect(g.closureRateMps).toBeCloseTo(0, 3);
  });

  it('matches a finite difference of range over a short step', () => {
    const p = { lat: 52, lon: 4, speedMps: 230, headingDeg: 75 };
    const q = { lat: 51, lon: 6, speedMps: 180, headingDeg: 200 };
    const dt = 1;
    const before = distanceM(projectPosition(p, -dt), projectPosition(q, -dt));
    const after = distanceM(projectPosition(p, dt), projectPosition(q, dt));
    expect(relativeGeometry(p, q).closureRateMps).toBeCloseTo((before - after) / (2 * dt), 1);
  });

  it('returns zeros for coincident tracks', () => {
    expect(relativeGeometry(a, a)).toEqual({
      rangeM: 0,
      bearingDeg: 0,
      reciprocalBearingDeg: 0,
      closureRateMps: 0,
    });
  });
});
