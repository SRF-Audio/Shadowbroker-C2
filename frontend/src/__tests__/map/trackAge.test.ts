import { describe, expect, it } from 'vitest';
import { trackAgeSeconds } from '@/lib/trackAge';

describe('trackAgeSeconds', () => {
  const now = 1_700_000_000_000;

  it('measures age from the position time', () => {
    expect(trackAgeSeconds(now / 1000 - 40, now, 3)).toBeCloseTo(40, 3);
  });

  it('is unaffected by the fallback when the position time is plausible', () => {
    expect(trackAgeSeconds(now / 1000 - 40, now, 0)).toBeCloseTo(40, 3);
    expect(trackAgeSeconds(now / 1000 - 40, now, 14)).toBeCloseTo(40, 3);
  });

  it('falls back when the position time is missing', () => {
    expect(trackAgeSeconds(undefined, now, 7)).toBe(7);
    expect(trackAgeSeconds(null, now, 7)).toBe(7);
  });

  it('falls back when the position time is ahead of the browser clock', () => {
    expect(trackAgeSeconds(now / 1000 + 90, now, 7)).toBe(7);
  });

  it('tolerates a few seconds of clock difference', () => {
    expect(trackAgeSeconds(now / 1000 + 3, now, 7)).toBe(0);
  });

  it('falls back beyond the maximum age when one is given', () => {
    expect(trackAgeSeconds(now / 1000 - 3600, now, 7, 600_000)).toBe(7);
    expect(trackAgeSeconds(now / 1000 - 3600, now, 7)).toBeCloseTo(3600, 3);
  });
});
