import React from 'react';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

vi.mock('react-map-gl/maplibre', () => ({
  Marker: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
}));

import BullseyeLayer from '@/components/map/BullseyeLayer';
import MapContextMenu from '@/components/map/MapContextMenu';
import type { BullseyeAnchor } from '@/lib/bullseye';

const anchor: BullseyeAnchor = { kind: 'pin', lng: 0, lat: 0, label: 'Alpha' };
const format = (target: [number, number]) => `T${target[0]},${target[1]}`;

beforeEach(() => localStorage.clear());
afterEach(cleanup);

describe('BullseyeLayer', () => {
  it('renders nothing without an anchor', () => {
    render(<BullseyeLayer anchor={null} format={format} primary={[1, 1]} secondary={null} onClear={vi.fn()} />);
    expect(screen.queryByTestId('bullseye-readout')).toBeNull();
  });

  it('shows a row per selected track and the anchor label', () => {
    render(<BullseyeLayer anchor={anchor} format={format} primary={[1, 2]} secondary={[3, 4]} onClear={vi.fn()} />);
    const readout = screen.getByTestId('bullseye-readout').textContent ?? '';
    expect(readout).toContain('BULLSEYE Alpha');
    expect(readout).toContain('PRI T1,2');
    expect(readout).toContain('SEC T3,4');
    expect(screen.getByTestId('bullseye-marker')).toBeTruthy();
  });

  it('omits rows for tracks that are not selected', () => {
    render(<BullseyeLayer anchor={anchor} format={format} primary={null} secondary={[3, 4]} onClear={vi.fn()} />);
    const readout = screen.getByTestId('bullseye-readout').textContent ?? '';
    expect(readout).not.toContain('PRI');
    expect(readout).toContain('SEC');
  });

  it('clears the bullseye from the readout', () => {
    const onClear = vi.fn();
    render(<BullseyeLayer anchor={anchor} format={format} primary={null} secondary={null} onClear={onClear} />);
    fireEvent.click(screen.getByTestId('bullseye-clear'));
    expect(onClear).toHaveBeenCalledOnce();
  });
});

describe('MapContextMenu', () => {
  it('runs the chosen item then closes', () => {
    const onSelect = vi.fn();
    const onClose = vi.fn();
    render(<MapContextMenu x={5} y={6} onClose={onClose} items={[{ key: 'a', label: 'Set primary bullseye', onSelect }]} />);
    fireEvent.click(screen.getByRole('menuitem', { name: 'Set primary bullseye' }));
    expect(onSelect).toHaveBeenCalledOnce();
    expect(onClose).toHaveBeenCalledOnce();
  });

  it('closes on Escape and on a backdrop click', () => {
    const onClose = vi.fn();
    render(<MapContextMenu x={0} y={0} onClose={onClose} items={[]} />);
    fireEvent.keyDown(window, { key: 'Escape' });
    fireEvent.mouseDown(screen.getByTestId('map-context-backdrop'));
    expect(onClose).toHaveBeenCalledTimes(2);
  });
});
