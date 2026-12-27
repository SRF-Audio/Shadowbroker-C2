import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';

import NewsFeed from '@/components/NewsFeed';

const tracked = (extra: Record<string, unknown>) => ({
  icao24: 'a835af',
  callsign: 'N628TS',
  model: 'GLF6',
  type_name: 'GULFSTREAM G650',
  registration: 'N628TS',
  alert_category: 'Business',
  alert_color: 'pink',
  alert_operator: 'Example Operator',
  alert_type: 'Gulfstream G650',
  ...extra,
});

let flights: Record<string, unknown>[] = [];

vi.mock('@/hooks/useDataStore', () => ({
  useDataKeys: () => ({ tracked_flights: flights }),
}));

vi.mock('@/components/WikiImage', () => ({
  default: ({ label }: { label: string }) => <div data-testid="operator-image">{label}</div>,
}));

beforeEach(() => {
  vi.stubGlobal(
    'fetch',
    vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({
        image_url: 'https://t.plnspttrs.net/a_280.jpg',
        page_url: 'https://www.planespotters.net/photo/1/x',
        photographer: 'Demo Borstell',
      }),
    }),
  );
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe('tracked aircraft panel photo', () => {
  it('shows the airframe photo and the operator image for a non-military tracked aircraft', async () => {
    flights = [tracked({ alert_military: false })];
    render(<NewsFeed selectedEntity={{ type: 'tracked_flight', id: 'a835af' }} />);
    await waitFor(() => expect(screen.getByText(/Planespotters\.net/)).toBeTruthy());
    expect(screen.getByTestId('operator-image')).toBeTruthy();
  });

  it('shows only the airframe photo for a military tracked aircraft', async () => {
    flights = [tracked({ alert_military: true })];
    render(<NewsFeed selectedEntity={{ type: 'tracked_flight', id: 'a835af' }} />);
    await waitFor(() => expect(screen.getByText(/Planespotters\.net/)).toBeTruthy());
    expect(screen.queryByTestId('operator-image')).toBeNull();
  });
});
