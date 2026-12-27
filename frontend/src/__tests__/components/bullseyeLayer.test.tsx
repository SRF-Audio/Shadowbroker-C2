import React from 'react';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

vi.mock('react-map-gl/maplibre', () => ({
  Marker: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
}));

import BullseyeLayer from '@/components/map/BullseyeLayer';
import BullseyeStatusCell from '@/components/BullseyeStatusCell';
import MapContextMenu from '@/components/map/MapContextMenu';
import { NO_BULLSEYES, type BullseyeAnchor } from '@/lib/bullseye';

const alpha: BullseyeAnchor = { kind: 'pin', lng: 0, lat: 0, label: 'Alpha' };
const bravo: BullseyeAnchor = { kind: 'point', lng: 1, lat: 1, label: 'Bravo' };
const fmtP = (t: [number, number]) => `P>${t[0]},${t[1]}`;
const fmtS = (t: [number, number]) => `S>${t[0]},${t[1]}`;

beforeEach(() => localStorage.clear());
afterEach(cleanup);

function layer(props: Partial<React.ComponentProps<typeof BullseyeLayer>>) {
  return render(
    <BullseyeLayer
      bullseyes={NO_BULLSEYES}
      formatPrimary={fmtP}
      formatSecondary={fmtS}
      primary={null}
      secondary={null}
      onClear={vi.fn()}
      {...props}
    />,
  );
}

describe('BullseyeLayer', () => {
  it('draws nothing without bullseyes or selection', () => {
    layer({});
    expect(screen.queryByTestId('bullseye-readout')).toBeNull();
    expect(screen.queryByTestId('bullseye-marker-primary')).toBeNull();
  });

  it('keeps the rings on the map without any selected track and hides the box', () => {
    layer({ bullseyes: { primary: alpha, secondary: bravo } });
    expect(screen.getByTestId('bullseye-marker-primary')).toBeTruthy();
    expect(screen.getByTestId('bullseye-marker-secondary')).toBeTruthy();
    expect(screen.queryByTestId('bullseye-readout')).toBeNull();
  });

  it('lists each bullseye with a row per selected track', () => {
    layer({ bullseyes: { primary: alpha, secondary: bravo }, primary: [1, 2], secondary: [3, 4] });
    const first = screen.getByTestId('bullseye-readout-primary').textContent ?? '';
    const second = screen.getByTestId('bullseye-readout-secondary').textContent ?? '';
    expect(first).toContain('BULLSEYE P Alpha');
    expect(first).toContain('PRI P>1,2');
    expect(first).toContain('SEC P>3,4');
    expect(second).toContain('BULLSEYE S Bravo');
    expect(second).toContain('PRI S>1,2');
  });

  it('shows only the bullseye that is set', () => {
    layer({ bullseyes: { primary: null, secondary: bravo }, secondary: [3, 4] });
    expect(screen.queryByTestId('bullseye-readout-primary')).toBeNull();
    const second = screen.getByTestId('bullseye-readout-secondary').textContent ?? '';
    expect(second).not.toContain('PRI');
    expect(second).toContain('SEC S>3,4');
  });

  it('clears the chosen bullseye', () => {
    const onClear = vi.fn();
    layer({ bullseyes: { primary: alpha, secondary: bravo }, primary: [1, 2], onClear });
    fireEvent.click(screen.getByTestId('bullseye-clear-secondary'));
    expect(onClear).toHaveBeenCalledWith('secondary');
  });
});

describe('BullseyeStatusCell', () => {
  it('renders nothing when no bullseye is set', () => {
    render(<BullseyeStatusCell bullseyes={NO_BULLSEYES} cursor={{ lat: 1, lng: 1 }} />);
    expect(screen.queryByTestId('bullseye-cell')).toBeNull();
  });

  it('shows one line per set bullseye with bearing and range to the cursor', () => {
    render(
      <BullseyeStatusCell bullseyes={{ primary: alpha, secondary: bravo }} cursor={{ lat: 1, lng: 0 }} />,
    );
    expect(screen.getByTestId('bullseye-line-primary').textContent).toContain('P 360T · 59.7 nm');
    expect(screen.getByTestId('bullseye-line-secondary').textContent).toContain('S ');
    expect(screen.getByTestId('bullseye-chip-primary').textContent).toBe('BULLSEYE P 360T · 59.7 nm');
    expect(screen.getByTestId('bullseye-chip-secondary').textContent).toContain('BULLSEYE S ');
  });

  it('shows only the bullseye that is set', () => {
    render(
      <BullseyeStatusCell bullseyes={{ primary: null, secondary: bravo }} cursor={{ lat: 1, lng: 0 }} />,
    );
    expect(screen.queryByTestId('bullseye-line-primary')).toBeNull();
    expect(screen.queryByTestId('bullseye-chip-primary')).toBeNull();
    expect(screen.getByTestId('bullseye-line-secondary')).toBeTruthy();
    expect(screen.getByTestId('bullseye-chip-secondary')).toBeTruthy();
  });

  it('shows a dash while the cursor is off the map', () => {
    render(<BullseyeStatusCell bullseyes={{ primary: alpha, secondary: null }} cursor={null} />);
    expect(screen.getByTestId('bullseye-line-primary').textContent).toContain('—');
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
