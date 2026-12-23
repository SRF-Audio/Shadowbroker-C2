import React from 'react';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import ScaleBar from '@/components/ScaleBar';
import { UNIT_SYSTEM_STORAGE_KEY, readUnitSystem } from '@/lib/unitSystem';
import { VECTOR_MINUTES_STORAGE_KEY } from '@/lib/vectorTime';

beforeEach(() => localStorage.clear());
afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

function mount() {
  return render(<ScaleBar zoom={8} latitude={52} />);
}

describe('scale bar unit system', () => {
  it('defaults to nautical when nothing is stored', () => {
    mount();
    expect(screen.getByRole('button', { name: 'nm' })).toBeTruthy();
    expect(readUnitSystem()).toBe('nautical');
  });

  it('cycles nautical, metric, imperial and back', () => {
    mount();
    fireEvent.click(screen.getByRole('button', { name: 'nm' }));
    expect(screen.getByRole('button', { name: 'km' })).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'km' }));
    expect(screen.getByRole('button', { name: 'mi' })).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'mi' }));
    expect(screen.getByRole('button', { name: 'nm' })).toBeTruthy();
  });

  it('keeps the chosen system after the scale bar is remounted', () => {
    const first = mount();
    fireEvent.click(screen.getByRole('button', { name: 'nm' }));
    first.unmount();

    mount();
    expect(screen.getByRole('button', { name: 'km' })).toBeTruthy();
    expect(localStorage.getItem(UNIT_SYSTEM_STORAGE_KEY)).toBe('metric');
  });

  it('starts in the stored system', () => {
    localStorage.setItem(UNIT_SYSTEM_STORAGE_KEY, 'imperial');
    mount();
    expect(screen.getByRole('button', { name: 'mi' })).toBeTruthy();
  });

  it('reads the earlier km and mi values', () => {
    localStorage.setItem(UNIT_SYSTEM_STORAGE_KEY, 'km');
    expect(readUnitSystem()).toBe('metric');
    localStorage.setItem(UNIT_SYSTEM_STORAGE_KEY, 'mi');
    expect(readUnitSystem()).toBe('imperial');
  });

  it('ignores an unrecognised stored value', () => {
    localStorage.setItem(UNIT_SYSTEM_STORAGE_KEY, 'furlongs');
    expect(readUnitSystem()).toBe('nautical');
  });

  it('uses the sb_ prefixed storage key', () => {
    expect(UNIT_SYSTEM_STORAGE_KEY).toBe('sb_distance_unit');
  });

  it('still cycles when localStorage throws', async () => {
    vi.resetModules();
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => {
      throw new Error('storage disabled');
    });
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
      throw new Error('storage disabled');
    });
    const fresh = await import('@/lib/unitSystem');
    expect(fresh.readUnitSystem()).toBe('nautical');
    fresh.writeUnitSystem('metric');
    expect(fresh.readUnitSystem()).toBe('metric');
    fresh.writeUnitSystem('imperial');
    expect(fresh.readUnitSystem()).toBe('imperial');
  });

  it('cycles the velocity vector time through 1, 2 and 5 minutes', () => {
    mount();
    expect(screen.getByRole('button', { name: 'Vector 5 min' })).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'Vector 5 min' }));
    expect(screen.getByRole('button', { name: 'Vector 1 min' })).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'Vector 1 min' }));
    expect(screen.getByRole('button', { name: 'Vector 2 min' })).toBeTruthy();
    expect(localStorage.getItem(VECTOR_MINUTES_STORAGE_KEY)).toBe('2');
  });
});
