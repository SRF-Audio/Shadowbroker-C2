import { describe, expect, it } from 'vitest';

import {
  convertRange,
  formatRange,
  formatSpeed,
  metersToRange,
  milesToUnit,
  nextUnitSystem,
  rangeToMeters,
  unitToMiles,
} from '@/lib/unitSystem';

describe('range conversion', () => {
  it('converts between meters and each range unit', () => {
    expect(rangeToMeters(1, 'nautical')).toBe(1852);
    expect(rangeToMeters(1, 'metric')).toBe(1000);
    expect(rangeToMeters(1, 'imperial')).toBeCloseTo(1609.344, 6);
    expect(metersToRange(3704, 'nautical')).toBe(2);
  });

  it('converts between systems', () => {
    expect(convertRange(1, 'nautical', 'metric')).toBeCloseTo(1.852, 6);
    expect(convertRange(100, 'imperial', 'metric')).toBeCloseTo(160.9344, 4);
    expect(convertRange(10, 'nautical', 'nautical')).toBe(10);
  });

  it('keeps the miles used by the Near Me query exact', () => {
    expect(unitToMiles(160.9344, 'metric')).toBeCloseTo(100, 5);
    expect(milesToUnit(100, 'metric')).toBeCloseTo(160.9344, 4);
    expect(unitToMiles(100, 'imperial')).toBe(100);
    expect(unitToMiles(100, 'nautical')).toBeCloseTo(115.0779, 3);
  });
});

describe('formatRange', () => {
  it('formats long ranges in the system unit', () => {
    expect(formatRange(37.5 * 1852, 'nautical')).toBe('38 nm');
    expect(formatRange(5000, 'nautical')).toBe('2.7 nm');
    expect(formatRange(5000, 'metric')).toBe('5.0 km');
    expect(formatRange(5000, 'imperial')).toBe('3.1 mi');
  });

  it('drops to meters or feet under one unit', () => {
    expect(formatRange(500, 'nautical')).toBe('500 m');
    expect(formatRange(500, 'metric')).toBe('500 m');
    expect(formatRange(500, 'imperial')).toBe('1640 ft');
  });
});

describe('formatSpeed', () => {
  it('formats knots in each system', () => {
    expect(formatSpeed(450, 'nautical')).toBe('450 kt');
    expect(formatSpeed(450, 'metric')).toBe('833 km/h');
    expect(formatSpeed(450, 'imperial')).toBe('518 mph');
  });

  it('shows dashes for missing or negative speed', () => {
    expect(formatSpeed(null, 'nautical')).toBe('---');
    expect(formatSpeed(-1, 'metric')).toBe('---');
  });
});

describe('nextUnitSystem', () => {
  it('walks nautical, metric, imperial and wraps', () => {
    expect(nextUnitSystem('nautical')).toBe('metric');
    expect(nextUnitSystem('metric')).toBe('imperial');
    expect(nextUnitSystem('imperial')).toBe('nautical');
  });
});
