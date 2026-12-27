import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import {
  BULLSEYE_STORAGE_KEY,
  LEGACY_BULLSEYE_STORAGE_KEY,
  bullseyeBearingRange,
  bullseyeReadout,
  parseBullseye,
  parseBullseyes,
  readBullseyes,
  resolveBullseyeAnchor,
  writeBullseye,
  type BullseyeAnchor,
} from '@/lib/bullseye';

const clicked = { lng: 4, lat: 52 };

beforeEach(() => localStorage.clear());
afterEach(() => localStorage.clear());

describe('resolveBullseyeAnchor', () => {
  it('uses the clicked point when nothing is under the cursor', () => {
    expect(resolveBullseyeAnchor(clicked, null)).toEqual({
      kind: 'point',
      lng: 4,
      lat: 52,
      label: 'Point',
    });
  });

  it('snaps to a pin at the pin position with its label', () => {
    const anchor = resolveBullseyeAnchor(clicked, {
      layerId: 'ai-intel-pin-layer',
      properties: { id: 'p1', label: 'Rendezvous' },
      coordinates: [4.1, 52.1],
    });
    expect(anchor).toEqual({ kind: 'pin', lng: 4.1, lat: 52.1, label: 'Rendezvous' });
  });

  it('snaps to a stationary track', () => {
    const anchor = resolveBullseyeAnchor(clicked, {
      layerId: 'cctv-layer',
      properties: { type: 'cctv', id: 'c9', name: 'Harbour cam' },
      coordinates: [4.2, 52.2],
      speedKnots: null,
    });
    expect(anchor).toEqual({ kind: 'track', lng: 4.2, lat: 52.2, label: 'Harbour cam' });
  });

  it('does not snap to a moving track', () => {
    const anchor = resolveBullseyeAnchor(clicked, {
      layerId: 'flights-layer',
      properties: { type: 'flight', id: 'abc', name: 'KLM1' },
      coordinates: [4.2, 52.2],
      speedKnots: 420,
    });
    expect(anchor.kind).toBe('point');
    expect(anchor.lng).toBe(4);
  });

  it('does not snap to a cluster', () => {
    const anchor = resolveBullseyeAnchor(clicked, {
      layerId: 'cctv-clusters',
      properties: { cluster: true, type: 'cctv', id: 'x' },
      coordinates: [4.2, 52.2],
    });
    expect(anchor.kind).toBe('point');
  });
});

describe('bullseyeReadout', () => {
  const anchor: BullseyeAnchor = { kind: 'point', lng: 0, lat: 0, label: 'Point' };

  it('reports true bearing and range in nautical miles', () => {
    expect(bullseyeReadout(anchor, [0, 1], 'nautical')).toBe('BULLS 360T · 60.0 nm');
  });

  it('reports magnetic bearing when a declination is known', () => {
    expect(bullseyeReadout(anchor, [1, 0], 'nautical', 'magnetic', 10)).toMatch(/^BULLS 080M · /);
  });

  it('falls back to true when magnetic is requested without a declination', () => {
    expect(bullseyeReadout(anchor, [1, 0], 'nautical', 'magnetic', null)).toMatch(/^BULLS 090T · /);
  });

  it('follows the unit system', () => {
    expect(bullseyeReadout(anchor, [0, 1], 'metric')).toMatch(/km$/);
  });
});

describe('persistence', () => {
  const pin: BullseyeAnchor = { kind: 'pin', lng: 4, lat: 52, label: 'A' };
  const point: BullseyeAnchor = { kind: 'point', lng: 5, lat: 53, label: 'Point' };

  it('keeps primary and secondary separately', () => {
    writeBullseye('primary', pin);
    writeBullseye('secondary', point);
    expect(readBullseyes()).toEqual({ primary: pin, secondary: point });
    writeBullseye('primary', null);
    expect(readBullseyes()).toEqual({ primary: null, secondary: point });
  });

  it('carries a saved single bullseye over as the primary', () => {
    localStorage.setItem(LEGACY_BULLSEYE_STORAGE_KEY, JSON.stringify(pin));
    expect(readBullseyes()).toEqual({ primary: pin, secondary: null });
    writeBullseye('secondary', point);
    expect(localStorage.getItem(LEGACY_BULLSEYE_STORAGE_KEY)).toBeNull();
    expect(readBullseyes()).toEqual({ primary: pin, secondary: point });
  });

  it('rejects malformed or out of range values', () => {
    expect(parseBullseye('not json')).toBeNull();
    expect(parseBullseye(JSON.stringify({ kind: 'point', lng: 4, lat: 99, label: '' }))).toBeNull();
    expect(parseBullseye(JSON.stringify({ kind: 'other', lng: 4, lat: 5, label: '' }))).toBeNull();
    localStorage.setItem(BULLSEYE_STORAGE_KEY, '{');
    expect(readBullseyes()).toEqual({ primary: null, secondary: null });
    expect(parseBullseyes(JSON.stringify({ primary: { kind: 'x' }, secondary: point }))).toEqual({
      primary: null,
      secondary: point,
    });
  });
});

describe('bullseyeBearingRange', () => {
  it('omits the BULLS prefix used by the tooltip', () => {
    const anchor: BullseyeAnchor = { kind: 'point', lng: 0, lat: 0, label: 'Point' };
    expect(bullseyeBearingRange(anchor, [0, 1], 'nautical')).toBe('360T · 60.0 nm');
  });
});
