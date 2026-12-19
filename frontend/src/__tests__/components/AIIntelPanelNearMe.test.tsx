import React from 'react';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import * as mapControlBus from '@/lib/mapControlBus';
import AIIntelPanel from '@/components/AIIntelPanel';
import { DISTANCE_UNIT_STORAGE_KEY, milesToUnit, unitToMiles } from '@/lib/distanceUnit';
import { PIN_FOCUS_ZOOM } from '@/lib/mapZoom';

vi.mock('@/hooks/useOperatorSession', () => ({ useOperatorSession: () => true }));

const nearMe = {
  ok: true,
  center: { lat: 52.08, lng: 4.31 },
  gdelt: [
    {
      name: 'Rotterdam',
      count: 4,
      distance_miles: 10,
      lat: 51.9,
      lng: 4.5,
      headlines: ['Port strike'],
      urls: ['https://example.invalid/strike'],
    },
  ],
  gdelt_count: 7,
  news: [
    {
      title: 'Harbour fire',
      link: 'https://example.invalid/fire',
      source: 'Example',
      distance_miles: 20,
      lat: 52.0,
      lng: 4.3,
    },
  ],
  news_count: 5,
};

describe('AIIntelPanel Near Me', () => {
  let fetchMock: ReturnType<typeof vi.fn>;

  beforeEach(() => {
    window.localStorage.clear();
    fetchMock = vi.fn(async (url: string) => ({
      ok: true,
      json: async () => {
        if (url.includes('/api/ai/news-near')) return nearMe;
        if (url.includes('/api/ai/layers')) return { layers: [] };
        if (url.includes('/api/ai/pins')) return { pins: [] };
        return {};
      },
    }));
    vi.stubGlobal('fetch', fetchMock);
    vi.stubGlobal('navigator', {
      ...navigator,
      geolocation: {
        getCurrentPosition: (ok: (p: unknown) => void) =>
          ok({ coords: { latitude: 52.08, longitude: 4.31 } }),
      },
    });
  });

  afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
  });

  it('converts distances between miles and kilometres', () => {
    expect(unitToMiles(160.9344, 'km')).toBeCloseTo(100, 5);
    expect(milesToUnit(100, 'km')).toBeCloseTo(160.9344, 4);
    expect(unitToMiles(100, 'mi')).toBe(100);
  });

  it('uses the global unit for radius buttons and the query, sent in miles', async () => {
    window.localStorage.setItem(DISTANCE_UNIT_STORAGE_KEY, 'km');
    render(<AIIntelPanel embedded onFlyTo={vi.fn()} />);
    expect(screen.getByText('250km')).toBeTruthy();
    fireEvent.click(screen.getByText('250km'));
    fireEvent.click(screen.getByText(/SCAN NEARBY \(250km\)/));
    await waitFor(() => screen.getByText(/Rotterdam/));
    const url = fetchMock.mock.calls.map((c) => String(c[0])).find((u) => u.includes('news-near'))!;
    const radius = Number(new URL(url, 'http://x').searchParams.get('radius'));
    expect(radius).toBeCloseTo(155.3, 1);
    expect(screen.getByText(/16\.1km/)).toBeTruthy();
  });

  it('says what was searched and how many matched', async () => {
    render(<AIIntelPanel embedded onFlyTo={vi.fn()} />);
    fireEvent.click(screen.getByText(/SCAN NEARBY/));
    await waitFor(() => screen.getByText(/7 events/));
    expect(screen.getByText(/5 news/)).toBeTruthy();
    expect(screen.getByText(/52\.08/)).toBeTruthy();
  });

  it('flies to a result, expands incident links and links the article', async () => {
    const onFlyTo = vi.fn();
    render(<AIIntelPanel embedded onFlyTo={onFlyTo} />);
    fireEvent.click(screen.getByText(/SCAN NEARBY/));
    fireEvent.click(await screen.findByText(/Rotterdam/));
    expect(onFlyTo).toHaveBeenCalledWith(51.9, 4.5, PIN_FOCUS_ZOOM);
    expect(screen.getByText('Port strike').getAttribute('href')).toBe('https://example.invalid/strike');
    fireEvent.click(screen.getByText(/Harbour fire/));
    expect(onFlyTo).toHaveBeenCalledWith(52.0, 4.3, PIN_FOCUS_ZOOM);
    const link = screen.getByRole('link', { name: /Open article: Harbour fire/ });
    expect(link.getAttribute('href')).toBe('https://example.invalid/fire');
    expect(link.getAttribute('target')).toBe('_blank');
  });

  it('searches around the map centre instead of the device', async () => {
    const unsub = mapControlBus.onRequest(() => ({
      ok: true,
      action: 'get_view_state',
      view: { center: { lat: 10.5, lng: 20.25 }, zoom: 5 },
    }));
    render(<AIIntelPanel embedded onFlyTo={vi.fn()} />);
    fireEvent.click(screen.getByText('MAP CENTRE'));
    fireEvent.click(screen.getByText(/SCAN NEARBY/));
    await waitFor(() => screen.getByText(/the map centre/));
    const url = fetchMock.mock.calls.map((c) => String(c[0])).find((u) => u.includes('news-near'))!;
    const params = new URL(url, 'http://x').searchParams;
    expect(params.get('lat')).toBe('10.5');
    expect(params.get('lng')).toBe('20.25');
    unsub();
  });

  it('searches around a chosen pin', async () => {
    fetchMock.mockImplementation(async (url: string) => ({
      ok: true,
      json: async () => {
        if (url.includes('/api/ai/news-near')) return nearMe;
        if (url.includes('/api/ai/layers')) return { layers: [] };
        if (url.includes('/api/ai/pins'))
          return { pins: [{ id: 'p1', layer_id: '', lat: 1.5, lng: 2.5, label: 'Harbour', metadata: {} }] };
        return {};
      },
    }));
    render(<AIIntelPanel embedded onFlyTo={vi.fn()} />);
    fireEvent.click(screen.getByText('PIN'));
    await screen.findByRole('option', { name: 'Harbour' });
    fireEvent.change(screen.getByLabelText('Near Me pin'), { target: { value: 'p1' } });
    fireEvent.click(screen.getByText(/SCAN NEARBY/));
    await waitFor(() => screen.getByText(/the chosen pin/));
    const url = fetchMock.mock.calls.map((c) => String(c[0])).find((u) => u.includes('news-near'))!;
    const params = new URL(url, 'http://x').searchParams;
    expect(params.get('lat')).toBe('1.5');
    expect(params.get('lng')).toBe('2.5');
  });
});
