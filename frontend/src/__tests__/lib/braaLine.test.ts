import { describe, expect, it } from 'vitest';
import { BRAA_LINE_SEGMENTS, buildBraaLine } from '@/lib/braaLine';

describe('buildBraaLine', () => {
  it('returns null without both ends or when they coincide', () => {
    expect(buildBraaLine(null, [0, 0], 'nautical')).toBeNull();
    expect(buildBraaLine([0, 0], null, 'nautical')).toBeNull();
    expect(buildBraaLine([4, 52], [4, 52], 'nautical')).toBeNull();
  });

  it('gives one degree of latitude as 60 nm due north', () => {
    const braa = buildBraaLine([0, 0], [0, 1], 'nautical');
    expect(braa?.bearingDeg).toBeCloseTo(0, 6);
    expect(braa?.rangeM).toBeCloseTo(111195, -1);
    expect(braa?.label).toBe('BRG 360 · 60.0 nm');
  });

  it('matches the great-circle figures for Amsterdam to London', () => {
    const braa = buildBraaLine([4.7683, 52.3105], [-0.4543, 51.47], 'nautical');
    expect(braa?.bearingDeg).toBeCloseTo(257.45, 1);
    expect(braa?.rangeM).toBeCloseTo(370300, -2);
  });

  it('re-labels the range live when the unit system changes', () => {
    expect(buildBraaLine([0, 0], [0, 1], 'metric')?.label).toBe('BRG 360 · 111 km');
    expect(buildBraaLine([0, 0], [0, 1], 'imperial')?.label).toBe('BRG 360 · 69.1 mi');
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
