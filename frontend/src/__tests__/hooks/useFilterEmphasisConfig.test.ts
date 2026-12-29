import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import {
  __resetFilterEmphasisConfigCache,
  useFilterEmphasisConfig,
  type FilterEmphasisConfig,
} from '@/hooks/useFilterEmphasisConfig';

const served: FilterEmphasisConfig = {
  fit: { enabled: true, margin_px: 80, min_zoom: 3, max_zoom: 9, duration_ms: 900 },
  highlight: { enabled: false, color: '#112233', width_px: 4, radius_px: 16, opacity: 0.7 },
};

describe('useFilterEmphasisConfig', () => {
  beforeEach(() => __resetFilterEmphasisConfigCache());
  afterEach(() => vi.unstubAllGlobals());

  it('has no values until the backend answers', () => {
    vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})));
    const { result } = renderHook(() => useFilterEmphasisConfig());
    expect(result.current).toBeNull();
  });

  it('serves exactly what the backend sent', async () => {
    const fetchMock = vi.fn(async () => ({ ok: true, json: async () => served }));
    vi.stubGlobal('fetch', fetchMock);
    const { result } = renderHook(() => useFilterEmphasisConfig());
    await waitFor(() => expect(result.current).toEqual(served));
    expect(String(fetchMock.mock.calls[0][0])).toMatch(/\/api\/filter-emphasis-config$/);
  });

  it('stays inert when the backend request fails', async () => {
    const fetchMock = vi.fn(async () => ({ ok: false, json: async () => ({}) }));
    vi.stubGlobal('fetch', fetchMock);
    const { result } = renderHook(() => useFilterEmphasisConfig());
    await waitFor(() => expect(fetchMock).toHaveBeenCalled());
    expect(result.current).toBeNull();
  });
});
