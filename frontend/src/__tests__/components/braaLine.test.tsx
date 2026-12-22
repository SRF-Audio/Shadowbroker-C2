import React from 'react';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

vi.mock('react-map-gl/maplibre', () => ({
  Marker: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
  Source: ({ children }: { children: React.ReactNode }) => <div data-testid="braa-source">{children}</div>,
  Layer: () => null,
}));

import BraaLine from '@/components/map/BraaLine';
import { UNIT_SYSTEM_STORAGE_KEY } from '@/lib/unitSystem';
import { BEARING_REFERENCE_STORAGE_KEY } from '@/lib/bearingReference';
import { clearDeclinationCacheForTests } from '@/hooks/useMagneticDeclination';

function mockDeclination(body: unknown) {
  const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => body });
  vi.stubGlobal('fetch', fetchMock);
  return fetchMock;
}

beforeEach(() => {
  localStorage.clear();
  clearDeclinationCacheForTests();
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe('BraaLine', () => {
  it('draws nothing until both tracks are selected', () => {
    render(<BraaLine primary={[0, 0]} secondary={null} />);
    expect(screen.queryByTestId('braa-label')).toBeNull();
  });

  it('labels bearing and range in nautical miles by default', () => {
    render(<BraaLine primary={[0, 0]} secondary={[0, 1]} />);
    expect(screen.getByTestId('braa-label').textContent).toBe('BRG 360T · 60.0 nm');
  });

  it('adds closure rate and target flight level when both tracks report motion', () => {
    render(
      <BraaLine
        primary={[0, 0]}
        secondary={[0, 1]}
        primaryMotion={{ speedKnots: 300, headingDeg: 0 }}
        secondaryMotion={{ speedKnots: 200, headingDeg: 180, altitudeMeters: 10668 }}
      />,
    );
    expect(screen.getByTestId('braa-label').textContent).toBe(
      'BRG 360T · 60.0 nm · CLO +500 kt · FL350',
    );
  });

  it('follows the global unit setting', () => {
    localStorage.setItem(UNIT_SYSTEM_STORAGE_KEY, 'metric');
    render(<BraaLine primary={[0, 0]} secondary={[0, 1]} />);
    expect(screen.getByTestId('braa-label').textContent).toBe('BRG 360T · 111 km');
  });

  it('shows the magnetic bearing once the backend gives a declination', async () => {
    localStorage.setItem(BEARING_REFERENCE_STORAGE_KEY, 'magnetic');
    const fetchMock = mockDeclination({ available: true, declination_deg: 3 });
    render(<BraaLine primary={[0, 0]} secondary={[1, 0]} />);
    await waitFor(() =>
      expect(screen.getByTestId('braa-label').textContent).toBe('BRG 087M · 60.0 nm'),
    );
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(String(fetchMock.mock.calls[0][0])).toContain('/api/magnetic-declination?lat=0&lng=0');
  });

  it('stays on true and says so when the backend has no key', async () => {
    localStorage.setItem(BEARING_REFERENCE_STORAGE_KEY, 'magnetic');
    mockDeclination({ available: false, reason: 'not_configured' });
    render(<BraaLine primary={[0, 0]} secondary={[1, 0]} />);
    await waitFor(() => expect(screen.getByTestId('braa-label').title).toMatch(/unavailable/));
    expect(screen.getByTestId('braa-label').textContent).toBe('BRG 090T · 60.0 nm');
  });

  it('toggles between true and magnetic on click and remembers the choice', async () => {
    const fetchMock = mockDeclination({ available: true, declination_deg: 3 });
    render(<BraaLine primary={[0, 0]} secondary={[1, 0]} />);
    expect(fetchMock).not.toHaveBeenCalled();
    fireEvent.click(screen.getByTestId('braa-label'));
    await waitFor(() =>
      expect(screen.getByTestId('braa-label').textContent).toBe('BRG 087M · 60.0 nm'),
    );
    expect(localStorage.getItem(BEARING_REFERENCE_STORAGE_KEY)).toBe('magnetic');
    fireEvent.click(screen.getByTestId('braa-label'));
    expect(screen.getByTestId('braa-label').textContent).toBe('BRG 090T · 60.0 nm');
  });
});
