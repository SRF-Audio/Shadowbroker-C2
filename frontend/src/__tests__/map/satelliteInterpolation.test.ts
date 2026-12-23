import { describe, expect, it } from 'vitest';
import { satelliteAgeSeconds, wrapLongitude } from '@/components/map/hooks/useInterpolation';

describe('satelliteAgeSeconds', () => {
  const now = 1_700_000_000_000;

  it('measures age from the satellite position timestamp', () => {
    expect(satelliteAgeSeconds(now / 1000 - 40, now, 3)).toBeCloseTo(40, 3);
  });

  it('is unaffected by the shared baseline when the timestamp is plausible', () => {
    expect(satelliteAgeSeconds(now / 1000 - 40, now, 0)).toBeCloseTo(40, 3);
    expect(satelliteAgeSeconds(now / 1000 - 40, now, 14)).toBeCloseTo(40, 3);
  });

  it('falls back when the timestamp is missing', () => {
    expect(satelliteAgeSeconds(undefined, now, 7)).toBe(7);
    expect(satelliteAgeSeconds(null, now, 7)).toBe(7);
  });

  it('falls back when the browser clock is behind the server', () => {
    expect(satelliteAgeSeconds(now / 1000 + 90, now, 7)).toBe(7);
  });

  it('falls back when the timestamp is implausibly old', () => {
    expect(satelliteAgeSeconds(now / 1000 - 3600, now, 7)).toBe(7);
  });

  it('tolerates a few seconds of clock difference', () => {
    expect(satelliteAgeSeconds(now / 1000 + 3, now, 7)).toBe(0);
  });
});

describe('wrapLongitude', () => {
  it('wraps across the antimeridian', () => {
    expect(wrapLongitude(181.2)).toBeCloseTo(-178.8, 6);
    expect(wrapLongitude(-181.2)).toBeCloseTo(178.8, 6);
  });

  it('keeps in-range values', () => {
    expect(wrapLongitude(12.5)).toBe(12.5);
    expect(wrapLongitude(0)).toBe(0);
  });
});
