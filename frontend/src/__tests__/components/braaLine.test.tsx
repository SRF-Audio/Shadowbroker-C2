import React from 'react';
import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

vi.mock('react-map-gl/maplibre', () => ({
  Marker: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
  Source: ({ children }: { children: React.ReactNode }) => <div data-testid="braa-source">{children}</div>,
  Layer: () => null,
}));

import BraaLine from '@/components/map/BraaLine';
import { UNIT_SYSTEM_STORAGE_KEY } from '@/lib/unitSystem';

beforeEach(() => localStorage.clear());
afterEach(cleanup);

describe('BraaLine', () => {
  it('draws nothing until both tracks are selected', () => {
    render(<BraaLine primary={[0, 0]} secondary={null} />);
    expect(screen.queryByTestId('braa-label')).toBeNull();
  });

  it('labels bearing and range in nautical miles by default', () => {
    render(<BraaLine primary={[0, 0]} secondary={[0, 1]} />);
    expect(screen.getByTestId('braa-label').textContent).toBe('BRG 360 · 60.0 nm');
  });

  it('follows the global unit setting', () => {
    localStorage.setItem(UNIT_SYSTEM_STORAGE_KEY, 'metric');
    render(<BraaLine primary={[0, 0]} secondary={[0, 1]} />);
    expect(screen.getByTestId('braa-label').textContent).toBe('BRG 360 · 111 km');
  });
});
