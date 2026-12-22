import { act, renderHook } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import type { MapRef } from 'react-map-gl/maplibre';
import { useViewportBounds } from '@/components/map/hooks/useViewportBounds';

vi.mock('@/lib/liveDataViewport', () => ({ setLiveDataBounds: vi.fn() }));

function fakeMapRef(box: { w: number; s: number; e: number; n: number }) {
  const bounds = {
    getWest: () => box.w,
    getSouth: () => box.s,
    getEast: () => box.e,
    getNorth: () => box.n,
  };
  return { current: { getMap: () => ({ getBounds: () => bounds }) } as unknown as MapRef };
}

describe('useViewportBounds', () => {
  it('keeps the same mapBounds reference when the viewport has not moved', () => {
    const mapRef = fakeMapRef({ w: 0, s: 40, e: 10, n: 50 });
    const { result } = renderHook(() => useViewportBounds(mapRef, undefined, false));

    act(() => result.current.updateBounds());
    const first = result.current.mapBounds;
    act(() => result.current.updateBounds());
    act(() => result.current.updateBounds());

    expect(result.current.mapBounds).toBe(first);
  });

  it('publishes a new mapBounds reference when the viewport moves', () => {
    const box = { w: 0, s: 40, e: 10, n: 50 };
    const mapRef = fakeMapRef(box);
    const { result } = renderHook(() => useViewportBounds(mapRef, undefined, false));

    act(() => result.current.updateBounds());
    const first = result.current.mapBounds;
    box.w = 5;
    box.e = 15;
    act(() => result.current.updateBounds());

    expect(result.current.mapBounds).not.toBe(first);
    expect(result.current.mapBounds[0]).toBeCloseTo(3);
  });
});
