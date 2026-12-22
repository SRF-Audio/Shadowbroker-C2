import { describe, expect, it } from 'vitest';
import { distanceM, initialBearingDeg } from '@/lib/trackKinematics';
import { buildVelocityVector } from '@/lib/velocityVector';
import {
  DEFAULT_VECTOR_MINUTES,
  VECTOR_MINUTES_OPTIONS,
  nextVectorMinutes,
  parseVectorMinutes,
} from '@/lib/vectorTime';

const position: [number, number] = [4, 52];

describe('buildVelocityVector', () => {
  it('draws nothing for stationary, unknown or missing tracks', () => {
    expect(buildVelocityVector(null, 2)).toBeNull();
    expect(buildVelocityVector({ position, speedKnots: 0, headingDeg: 90 }, 2)).toBeNull();
    expect(buildVelocityVector({ position, speedKnots: null, headingDeg: 90 }, 2)).toBeNull();
    expect(buildVelocityVector({ position, speedKnots: 300, headingDeg: null }, 2)).toBeNull();
    expect(buildVelocityVector({ position, speedKnots: 300, headingDeg: 90 }, 0)).toBeNull();
  });

  it('projects the track forward by the chosen time along its heading', () => {
    const vector = buildVelocityVector({ position, speedKnots: 450, headingDeg: 90 }, 2);
    expect(vector?.distanceNm).toBeCloseTo(15, 6);
    expect(vector?.minutes).toBe(2);
    const tip = { lon: vector!.tip[0], lat: vector!.tip[1] };
    expect(distanceM({ lon: 4, lat: 52 }, tip)).toBeCloseTo(15 * 1852, -1);
    expect(initialBearingDeg({ lon: 4, lat: 52 }, tip)).toBeCloseTo(90, 0);
    expect(vector?.coordinates[0]).toEqual(position);
    expect(vector?.coordinates[1]).toEqual(vector?.tip);
  });

  it('scales its length with speed and time', () => {
    const slow = buildVelocityVector({ position, speedKnots: 100, headingDeg: 0 }, 1);
    const fast = buildVelocityVector({ position, speedKnots: 200, headingDeg: 0 }, 5);
    expect(fast!.distanceNm / slow!.distanceNm).toBeCloseTo(10, 6);
    expect(fast!.tip[1]).toBeGreaterThan(slow!.tip[1]);
  });
});

describe('vector time choices', () => {
  it('offers 1, 2 and 5 minutes and cycles through them', () => {
    expect([...VECTOR_MINUTES_OPTIONS]).toEqual([1, 2, 5]);
    expect(nextVectorMinutes(1)).toBe(2);
    expect(nextVectorMinutes(2)).toBe(5);
    expect(nextVectorMinutes(5)).toBe(1);
  });

  it('falls back to the default for anything else', () => {
    expect(parseVectorMinutes('2')).toBe(2);
    expect(parseVectorMinutes('7')).toBe(DEFAULT_VECTOR_MINUTES);
    expect(parseVectorMinutes(null)).toBe(DEFAULT_VECTOR_MINUTES);
  });
});
