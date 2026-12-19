import React from 'react';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';

import ScaleBar from '@/components/ScaleBar';
import { UNIT_SYSTEM_STORAGE_KEY, readUnitSystem } from '@/lib/unitSystem';

beforeEach(() => localStorage.clear());
afterEach(cleanup);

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
});
