import { describe, expect, it } from 'vitest';
import { BRAA_LINE_SEGMENTS, buildBraaLine, formatClosure, trueToMagnetic } from '@/lib/braaLine';

describe('buildBraaLine', () => {
  it('returns null without both ends or when they coincide', () => {
    expect(buildBraaLine(null, [0, 0], 'nautical')).toBeNull();
    expect(buildBraaLine([0, 0], null, 'nautical')).toBeNull();
    expect(buildBraaLine([4, 52], [4, 52], 'nautical')).toBeNull();
  });

  it('gives one degree of latitude as 60 nm due north', () => {
    const braa = buildBraaLine([0, 0], [0, 1], 'nautical');
    expect(braa?.bearingDeg).toBeCloseTo(0, 6);
    expect(braa?.rangeM).toBeCloseTo(110574.389, 2);
    expect(braa?.label).toBe('BRG 360T · 59.7 nm');
  });

  it('matches the great-circle figures for Amsterdam to London', () => {
    const braa = buildBraaLine([4.7683, 52.3105], [-0.4543, 51.47], 'nautical');
    expect(braa?.bearingDeg).toBeCloseTo(257.486, 2);
    expect(braa?.rangeM).toBeCloseTo(371424.171, 2);
  });

  it('re-labels the range live when the unit system changes', () => {
    expect(buildBraaLine([0, 0], [0, 1], 'metric')?.label).toBe('BRG 360T · 111 km');
    expect(buildBraaLine([0, 0], [0, 1], 'imperial')?.label).toBe('BRG 360T · 68.7 mi');
  });

  it('runs from primary to secondary and swaps with them', () => {
    const forward = buildBraaLine([4, 52], [6, 53], 'nautical');
    const back = buildBraaLine([6, 53], [4, 52], 'nautical');
    expect(forward?.coordinates).toHaveLength(BRAA_LINE_SEGMENTS + 1);
    expect(forward?.coordinates[0]).toEqual([4, 52]);
    expect(forward?.coordinates.at(-1)).toEqual([6, 53]);
    expect(back?.coordinates[0]).toEqual([6, 53]);
    expect(back?.rangeM).toBeCloseTo(forward?.rangeM ?? 0, 3);
  });

  it('keeps longitudes continuous across the antimeridian', () => {
    const braa = buildBraaLine([179, 0], [-179, 0], 'nautical');
    const lons = braa?.coordinates.map((c) => c[0]) ?? [];
    for (let i = 1; i < lons.length; i += 1) expect(Math.abs(lons[i] - lons[i - 1])).toBeLessThan(1);
    expect(braa?.bearingDeg).toBeCloseTo(90, 3);
  });
});

describe('magnetic bearing', () => {
  it('subtracts east declination and wraps below zero', () => {
    expect(trueToMagnetic(90, 5)).toBeCloseTo(85, 6);
    expect(trueToMagnetic(2, 5)).toBeCloseTo(357, 6);
    expect(trueToMagnetic(358, -5)).toBeCloseTo(3, 6);
  });

  it('labels magnetic when chosen and a declination is known', () => {
    const braa = buildBraaLine([0, 0], [1, 0], 'nautical', 'magnetic', 3);
    expect(braa?.magneticBearingDeg).toBeCloseTo(87, 6);
    expect(braa?.label).toBe('BRG 087M · 60.1 nm');
  });

  it('falls back to true when no declination is known', () => {
    const braa = buildBraaLine([0, 0], [1, 0], 'nautical', 'magnetic', null);
    expect(braa?.magneticBearingDeg).toBeNull();
    expect(braa?.label).toBe('BRG 090T · 60.1 nm');
  });

  it('keeps the true bearing when true is chosen', () => {
    expect(buildBraaLine([0, 0], [1, 0], 'nautical', 'true', 3)?.label).toBe('BRG 090T · 60.1 nm');
  });
});

describe('closure rate and altitude', () => {
  const head = { speedKnots: 300, headingDeg: 0 };

  it('adds no figures without motion data', () => {
    const braa = buildBraaLine([0, 0], [0, 1], 'nautical');
    expect(braa?.closureKnots).toBeNull();
    expect(braa?.targetAltitudeMeters).toBeNull();
  });

  it('sums closure for a head-on merge', () => {
    const braa = buildBraaLine([0, 0], [0, 1], 'nautical', 'true', null, {
      primary: head,
      secondary: { speedKnots: 200, headingDeg: 180, altitudeMeters: 10668 },
    });
    expect(braa?.closureKnots).toBeCloseTo(500, 3);
    expect(braa?.label).toBe('BRG 360T · 59.7 nm · CLO +500 kt · FL350');
  });

  it('reports a negative closure when the target runs away', () => {
    const braa = buildBraaLine([0, 0], [0, 1], 'nautical', 'true', null, {
      primary: { speedKnots: 100, headingDeg: 0 },
      secondary: { speedKnots: 250, headingDeg: 0 },
    });
    expect(braa?.closureKnots).toBeCloseTo(-150, 3);
    expect(braa?.label).toContain('CLO -150 kt');
  });

  it('is zero for a perpendicular crossing', () => {
    const braa = buildBraaLine([0, 0], [0, 1], 'nautical', 'true', null, {
      primary: { speedKnots: 0, headingDeg: null },
      secondary: { speedKnots: 300, headingDeg: 90 },
    });
    expect(braa?.closureKnots).toBeCloseTo(0, 3);
  });

  it('omits closure when either track has no speed or no heading', () => {
    const base = { primary: head };
    expect(
      buildBraaLine([0, 0], [0, 1], 'nautical', 'true', null, {
        ...base,
        secondary: { speedKnots: null, headingDeg: null },
      })?.closureKnots,
    ).toBeNull();
    expect(
      buildBraaLine([0, 0], [0, 1], 'nautical', 'true', null, {
        ...base,
        secondary: { speedKnots: 200, headingDeg: null },
      })?.closureKnots,
    ).toBeNull();
  });

  it('shows closure in the chosen unit system', () => {
    expect(formatClosure(100, 'metric')).toBe('+185 km/h');
    expect(formatClosure(-100, 'imperial')).toBe('-115 mph');
  });

  it('keeps the magnetic bearing alongside the extra figures', () => {
    const braa = buildBraaLine([0, 0], [1, 0], 'nautical', 'magnetic', 3, {
      primary: head,
      secondary: { speedKnots: 0, headingDeg: null, altitudeMeters: 3048 },
    });
    expect(braa?.label).toBe('BRG 087M · 60.1 nm · CLO +0 kt · FL100');
  });
});
