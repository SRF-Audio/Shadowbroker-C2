import { afterEach, describe, expect, it, vi } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';

import { useAircraftType } from '@/hooks/useAircraftType';

afterEach(() => {
  vi.unstubAllGlobals();
});

describe('useAircraftType', () => {
  it('shows exactly what the backend resolved for the type code', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ type_code: 'E35L', type_name: 'EMBRAER EMB-135 Legacy', wiki_title: 'Embraer Legacy 600' }),
    });
    vi.stubGlobal('fetch', fetchMock);
    const { result } = renderHook(() => useAircraftType('E35L'));
    await waitFor(() => expect(result.current.typeName).toBe('EMBRAER EMB-135 Legacy'));
    expect(result.current.wikiTitle).toBe('Embraer Legacy 600');
    expect(String(fetchMock.mock.calls[0][0])).toContain('/api/aircraft-types/E35L');
  });

  it('reports no type when the backend does not know the code', async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: false, json: async () => ({}) });
    vi.stubGlobal('fetch', fetchMock);
    const { result } = renderHook(() => useAircraftType('ZZZZ'));
    await waitFor(() => expect(fetchMock).toHaveBeenCalled());
    expect(result.current).toEqual({ typeCode: '', typeName: '', wikiTitle: null });
  });

  it('does not call the backend without a type code', () => {
    const fetchMock = vi.fn();
    vi.stubGlobal('fetch', fetchMock);
    const { result } = renderHook(() => useAircraftType(undefined));
    expect(fetchMock).not.toHaveBeenCalled();
    expect(result.current.wikiTitle).toBeNull();
  });
});
