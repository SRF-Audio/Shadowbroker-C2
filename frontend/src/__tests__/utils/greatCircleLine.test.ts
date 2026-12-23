import { describe, expect, it } from 'vitest';
import { greatCircleLine } from '@/utils/greatCircleLine';

describe('greatCircleLine', () => {
  it('goes the short way across the 180th meridian, with no long step', () => {
    const line = greatCircleLine([139.78, 35.55], [-122.31, 47.45]);
    expect(line[0]).toEqual([139.78, 35.55]);
    for (let i = 1; i < line.length; i++) expect(Math.abs(line[i][0] - line[i - 1][0])).toBeLessThan(10);
    const end = line[line.length - 1];
    expect(end[0]).toBeCloseTo(-122.31 + 360, 6);
    expect(end[1]).toBeCloseTo(47.45, 6);
    expect(Math.max(...line.map((p) => p[1]))).toBeGreaterThan(48);
  });

  it('keeps a short hop to two points and handles one place', () => {
    expect(greatCircleLine([8.5, 50], [8.6, 50.1])).toHaveLength(2);
    expect(greatCircleLine([10, 10], [10, 10])).toHaveLength(2);
  });
});
