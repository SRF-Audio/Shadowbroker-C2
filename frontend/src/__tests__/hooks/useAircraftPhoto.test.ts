import { afterEach, describe, expect, it, vi } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';

import { useAircraftPhoto } from '@/hooks/useAircraftPhoto';

afterEach(() => {
  vi.unstubAllGlobals();
});

describe('useAircraftPhoto', () => {
  it('returns the photo and credit the backend found for the hex', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({
        image_url: 'https://t.plnspttrs.net/a_280.jpg',
        page_url: 'https://www.planespotters.net/photo/1/x',
        photographer: 'Demo Borstell',
      }),
    });
    vi.stubGlobal('fetch', fetchMock);
    const { result } = renderHook(() => useAircraftPhoto('a835af'));
    await waitFor(() => expect(result.current.photo?.photographer).toBe('Demo Borstell'));
    expect(result.current.photo?.imageUrl).toBe('https://t.plnspttrs.net/a_280.jpg');
    expect(String(fetchMock.mock.calls[0][0])).toContain('/api/aircraft-photos/a835af');
  });

  it('reports no photo and stops loading when the backend has none', async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: false, status: 404, json: async () => ({}) });
    vi.stubGlobal('fetch', fetchMock);
    const { result } = renderHook(() => useAircraftPhoto('4840d6'));
    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(result.current.photo).toBeNull();
  });

  it('does not call the backend without a hex', () => {
    const fetchMock = vi.fn();
    vi.stubGlobal('fetch', fetchMock);
    const { result } = renderHook(() => useAircraftPhoto(undefined));
    expect(fetchMock).not.toHaveBeenCalled();
    expect(result.current).toEqual({ photo: null, loading: false });
  });
});
