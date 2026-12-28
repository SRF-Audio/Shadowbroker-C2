import React from 'react';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

vi.mock('react-map-gl/maplibre', () => ({
  Marker: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
}));

import BullseyeLayer from '@/components/map/BullseyeLayer';
import BullseyeStatusCell from '@/components/BullseyeStatusCell';
import MapContextMenu from '@/components/map/MapContextMenu';
import { NO_BULLSEYES, readBullseyes, writeBullseye, type BullseyeAnchor } from '@/lib/bullseye';

const alpha: BullseyeAnchor = { kind: 'pin', lng: 0, lat: 0, label: 'Alpha' };
const bravo: BullseyeAnchor = { kind: 'point', lng: 1, lat: 1, label: '' };
const fmtP = (t: [number, number]) => `P>${t[0]},${t[1]}`;
const fmtS = (t: [number, number]) => `S>${t[0]},${t[1]}`;

beforeEach(() => localStorage.clear());
afterEach(cleanup);

const ref = (position: [number, number], label: string) => ({ position, label });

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
    layer({ bullseyes: { primary: alpha, secondary: bravo }, primary: ref([1, 2], 'KLM1234'), secondary: ref([3, 4], 'PH-ABC'),
    });
    const first = screen.getByTestId('bullseye-readout-primary').textContent ?? '';
    const second = screen.getByTestId('bullseye-readout-secondary').textContent ?? '';
    expect(first).toContain('BULLSEYE P Alpha');
    expect(first).toContain('KLM1234P>1,2');
    expect(first).toContain('PH-ABCP>3,4');
    expect(first).not.toContain('PRI');
    expect(second).toContain('BULLSEYE S');
    expect(second).not.toContain('Point');
    expect(second).toContain('KLM1234S>1,2');
  });

  it('shows only the bullseye that is set', () => {
    layer({ bullseyes: { primary: null, secondary: bravo }, secondary: ref([3, 4], 'PH-ABC') });
    expect(screen.queryByTestId('bullseye-readout-primary')).toBeNull();
    const second = screen.getByTestId('bullseye-readout-secondary').textContent ?? '';
    expect(second).toContain('PH-ABCS>3,4');
  });

  it('clears the chosen bullseye', () => {
    const onClear = vi.fn();
    layer({ bullseyes: { primary: alpha, secondary: bravo }, primary: ref([1, 2], 'KLM1234'), onClear });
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

describe('BullseyeStatusCell context menu', () => {
  const both = { primary: alpha, secondary: bravo };

  it('offers the right clear options on the primary chip', () => {
    writeBullseye('primary', alpha);
    writeBullseye('secondary', bravo);
    render(<BullseyeStatusCell bullseyes={both} cursor={{ lat: 1, lng: 0 }} />);
    fireEvent.contextMenu(screen.getByTestId('bullseye-chip-primary'));
    expect(screen.getByRole('menuitem', { name: 'Clear primary bullseye' })).toBeTruthy();
    expect(screen.queryByRole('menuitem', { name: 'Clear secondary bullseye' })).toBeNull();
    fireEvent.click(screen.getByRole('menuitem', { name: 'Clear primary bullseye' }));
    expect(readBullseyes().primary).toBeNull();
    expect(readBullseyes().secondary).not.toBeNull();
  });

  it('clears both from the secondary cell', () => {
    writeBullseye('primary', alpha);
    writeBullseye('secondary', bravo);
    render(<BullseyeStatusCell bullseyes={both} cursor={{ lat: 1, lng: 0 }} />);
    fireEvent.contextMenu(screen.getByTestId('bullseye-line-secondary'));
    expect(screen.getByRole('menuitem', { name: 'Clear secondary bullseye' })).toBeTruthy();
    fireEvent.click(screen.getByRole('menuitem', { name: 'Clear both bullseyes' }));
    expect(readBullseyes()).toEqual(NO_BULLSEYES);
  });

  it('hides the clear both option when only one is set', () => {
    render(
      <BullseyeStatusCell bullseyes={{ primary: alpha, secondary: null }} cursor={{ lat: 1, lng: 0 }} />,
    );
    fireEvent.contextMenu(screen.getByTestId('bullseye-line-primary'));
    expect(screen.queryByRole('menuitem', { name: 'Clear both bullseyes' })).toBeNull();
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
