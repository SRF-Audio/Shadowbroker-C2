import { describe, expect, it } from 'vitest';
import { snapshotPosition } from '@/lib/snapshotPosition';
import { entityFromFeature } from '@/lib/trackSelection';

const point = { type: 'Point', coordinates: [3.5, 51.9] };

describe('snapshotPosition', () => {
  it('returns the point of a stationary object', () => {
    expect(snapshotPosition(point, { id: 1, type: 'fishing_event' })).toEqual([3.5, 51.9]);
  });

  it('refuses objects that carry motion fields', () => {
    expect(snapshotPosition(point, { speed_kmh: 80 })).toBeNull();
    expect(snapshotPosition(point, { sog: 0 })).toBeNull();
    expect(snapshotPosition(point, { heading: 90 })).toBeNull();
  });

  it('ignores empty motion fields', () => {
    expect(snapshotPosition(point, { speed_kmh: null, heading: '' })).toEqual([3.5, 51.9]);
  });

  it('refuses areas and bad coordinates', () => {
    expect(snapshotPosition({ type: 'Polygon', coordinates: [] }, {})).toBeNull();
    expect(snapshotPosition({ type: 'Point', coordinates: ['x', 1] }, {})).toBeNull();
    expect(snapshotPosition(null, {})).toBeNull();
  });
});

describe('entityFromFeature position', () => {
  it('carries the clicked point for stationary objects only', () => {
    const still = entityFromFeature({ properties: { id: 'k1', type: 'kiwisdr' }, geometry: point });
    expect(still?.position).toEqual([3.5, 51.9]);
    const moving = entityFromFeature({ properties: { id: 't1', type: 'train', speed_kmh: 90 }, geometry: point });
    expect(moving?.position).toBeUndefined();
  });
});
