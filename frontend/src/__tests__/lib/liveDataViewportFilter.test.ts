import { afterEach, describe, expect, it } from 'vitest';
import {
  appendLiveDataBoundsParams,
  getLiveDataBounds,
  hasActiveFilter,
  liveDataBoundsKey,
  setLiveDataBounds,
  setLiveDataFilterActive,
} from '@/lib/liveDataViewport';

const region = { south: 50, west: 2, north: 54, east: 8 };

describe('live data scope while a filter is set', () => {
  afterEach(() => {
    setLiveDataFilterActive(false);
    setLiveDataBounds(null);
  });

  it('limits live data to the view when no filter is set', () => {
    setLiveDataBounds(region);
    expect(getLiveDataBounds()).toEqual(region);
    expect(appendLiveDataBoundsParams('/api/live-data/fast')).toContain('s=50');
  });

  it('loads the whole world while a filter is set so every match is known', () => {
    setLiveDataBounds(region);
    setLiveDataFilterActive(true);
    expect(getLiveDataBounds()).toBeNull();
    expect(liveDataBoundsKey()).toBeNull();
    expect(appendLiveDataBoundsParams('/api/live-data/fast')).toBe('/api/live-data/fast');
  });

  it('returns to the view limit once the filter is cleared', () => {
    setLiveDataBounds(region);
    setLiveDataFilterActive(true);
    setLiveDataFilterActive(false);
    expect(getLiveDataBounds()).toEqual(region);
  });
});

describe('hasActiveFilter', () => {
  it('ignores filters with no selected values', () => {
    expect(hasActiveFilter({})).toBe(false);
    expect(hasActiveFilter({ ship_type: [] })).toBe(false);
    expect(hasActiveFilter({ ship_type: [], commercial_airline: ['KLM'] })).toBe(true);
  });
});
