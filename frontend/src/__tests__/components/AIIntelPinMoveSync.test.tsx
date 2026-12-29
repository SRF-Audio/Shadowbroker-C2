import React from 'react';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

vi.mock('react-map-gl/maplibre', () => ({
  Marker: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
}));

vi.mock('@/hooks/useOperatorSession', () => ({ useOperatorSession: () => true }));
import AIIntelPanel from '@/components/AIIntelPanel';
import { AIIntelPinDetail } from '@/components/map/AIIntelPinDetail';

const layerBase = { color: '#fff', source: 'user', visible: true, feed_url: '' };

describe('pin move sync', () => {
  let moved: boolean;

  beforeEach(() => {
    moved = false;
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string, init?: RequestInit) => {
        if (init?.method === 'PATCH') {
          moved = true;
          return { ok: true, json: async () => ({ ok: true, pin: {} }) };
        }
        let body: unknown = {};
        if (url.includes('/api/ai/layers')) {
          body = {
            layers: [
              { ...layerBase, id: 'l1', name: 'Harbours', pin_count: moved ? 1 : 0 },
            ],
          };
        } else if (url.includes('/api/ai/pins/p1')) {
          body = {
            ok: true,
            pin: {
              id: 'p1',
              lat: 52,
              lng: 4,
              label: 'Zandmotor',
              category: 'custom',
              color: '#fff',
              layer_id: moved ? 'l1' : '',
              comments: [],
              source: 'user',
            },
          };
        } else if (url.includes('/api/ai/pins')) {
          body = {
            pins: [
              {
                id: 'p1',
                lat: 52,
                lng: 4,
                label: 'Zandmotor',
                color: '#fff',
                layer_id: moved ? 'l1' : '',
              },
            ],
          };
        }
        return { ok: true, json: async () => body };
      }),
    );
  });

  afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
  });

  it('refreshes layer counts and notifies the map after a drag', async () => {
    const onPinsChanged = vi.fn();
    render(<AIIntelPanel embedded onFlyTo={vi.fn()} onPinsChanged={onPinsChanged} />);
    const row = (await screen.findByText('Zandmotor')).closest('[draggable="true"]')!;
    const target = await waitFor(() => {
      const el = document.querySelector('[data-layer-drop="l1"]');
      expect(el).toBeTruthy();
      return el!;
    });
    const dataTransfer = { setData: vi.fn(), effectAllowed: '' };
    fireEvent.dragStart(row, { dataTransfer });
    fireEvent.dragOver(target, { dataTransfer });
    fireEvent.drop(target, { dataTransfer });
    await waitFor(() => expect(onPinsChanged).toHaveBeenCalledTimes(1));
    await waitFor(() => expect(target.textContent).toContain('1'));
  });

  it('reloads the open pin when the refresh token changes', async () => {
    const { rerender } = render(<AIIntelPinDetail pinId="p1" onClose={() => {}} refreshToken={0} />);
    fireEvent.click(await screen.findByText('EDIT'));
    const select = (await screen.findAllByRole('combobox')).find((el) =>
      Array.from((el as HTMLSelectElement).options).some((o) => o.text === 'Ungrouped'),
    ) as HTMLSelectElement;
    await waitFor(() => expect(select.value).toBe(''));
    moved = true;
    rerender(<AIIntelPinDetail pinId="p1" onClose={() => {}} refreshToken={1} />);
    await waitFor(() => expect(select.value).toBe('l1'));
  });
});
