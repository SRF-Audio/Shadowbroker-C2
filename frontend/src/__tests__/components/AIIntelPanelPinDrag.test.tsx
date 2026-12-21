import React from 'react';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi, type Mock } from 'vitest';

vi.mock('@/hooks/useOperatorSession', () => ({ useOperatorSession: () => true }));
import AIIntelPanel from '@/components/AIIntelPanel';

const layers = [
  { id: 'l1', name: 'Harbours', color: '#fff', source: 'user', visible: true, feed_url: '' },
  {
    id: 'f1',
    name: 'Quake feed',
    color: '#f00',
    source: 'user',
    visible: true,
    feed_url: 'https://example.invalid/feed',
  },
];
const pins = [
  { id: 'p1', layer_id: 'l1', lat: 52.1, lng: 4.3, label: 'Scheveningen', color: '#fff' },
  { id: 'p2', layer_id: '', lat: 51.9, lng: 4.5, label: 'Rotterdam', color: '#fff' },
];

function drag(source: Element, target: Element) {
  const dataTransfer = { setData: vi.fn(), effectAllowed: '' };
  fireEvent.dragStart(source, { dataTransfer });
  fireEvent.dragOver(target, { dataTransfer });
  fireEvent.drop(target, { dataTransfer });
  fireEvent.dragEnd(source, { dataTransfer });
}

describe('AIIntelPanel pin drag between layers', () => {
  let patch: Mock;
  let patchOk: boolean;

  beforeEach(() => {
    patchOk = true;
    patch = vi.fn();
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string, init?: RequestInit) => {
        if (init?.method === 'PATCH') {
          patch(url, JSON.parse(String(init.body)));
          return patchOk
            ? { ok: true, json: async () => ({ ok: true, pin: {} }) }
            : { ok: false, status: 500, json: async () => ({}) };
        }
        const body = url.includes('/api/ai/layers')
          ? { layers }
          : url.includes('/api/ai/pins')
            ? { pins }
            : {};
        return { ok: true, json: async () => body };
      }),
    );
  });

  afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
  });

  it('moves an ungrouped pin into a layer', async () => {
    render(<AIIntelPanel embedded onFlyTo={vi.fn()} />);
    const row = (await screen.findByText('Rotterdam')).closest('[draggable="true"]')!;
    const target = document.querySelector('[data-layer-drop="l1"]')!;
    drag(row, target);
    await waitFor(() => expect(patch).toHaveBeenCalledTimes(1));
    expect(patch.mock.calls[0][0]).toContain('/api/ai/pins/p2');
    expect(patch.mock.calls[0][1]).toEqual({ layer_id: 'l1' });
  });

  it('moves a layer pin to ungrouped with an empty layer id', async () => {
    render(<AIIntelPanel embedded onFlyTo={vi.fn()} />);
    fireEvent.click(await screen.findByText('Harbours'));
    const row = (await screen.findByText('Scheveningen')).closest('[draggable="true"]')!;
    fireEvent.dragStart(row, { dataTransfer: { setData: vi.fn(), effectAllowed: '' } });
    const target = await waitFor(() => {
      const el = document.querySelector('[data-layer-drop=""]');
      expect(el).toBeTruthy();
      return el!;
    });
    fireEvent.dragOver(target);
    fireEvent.drop(target);
    await waitFor(() => expect(patch).toHaveBeenCalledTimes(1));
    expect(patch.mock.calls[0][1]).toEqual({ layer_id: '' });
  });

  it('does not accept drops on a feed layer', async () => {
    render(<AIIntelPanel embedded onFlyTo={vi.fn()} />);
    const row = (await screen.findByText('Rotterdam')).closest('[draggable="true"]')!;
    drag(row, document.querySelector('[data-layer-drop="f1"]')!);
    await new Promise((r) => setTimeout(r, 20));
    expect(patch).not.toHaveBeenCalled();
  });

  it('rolls the pin back when the move fails', async () => {
    patchOk = false;
    render(<AIIntelPanel embedded onFlyTo={vi.fn()} />);
    const row = (await screen.findByText('Rotterdam')).closest('[draggable="true"]')!;
    drag(row, document.querySelector('[data-layer-drop="l1"]')!);
    await waitFor(() => expect(patch).toHaveBeenCalled());
    await waitFor(() => expect(screen.getByText(/UNGROUPED \(1\)/)).toBeTruthy());
  });
});
