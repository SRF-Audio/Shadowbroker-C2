import { beforeEach, describe, expect, it } from 'vitest';

import type { DashboardData, SelectedEntity } from '@/types/dashboard';
import {
  EMPTY_SELECTION,
  TRACK_SELECTION_STORAGE_KEY,
  clearSelection,
  entityFromFeature,
  getTrackSelection,
  resetTrackSelection,
  restoreTrackSelection,
  sameTrack,
  setPrimary,
  setSecondary,
  swapSelection,
  togglePrimary,
  toggleSecondary,
  trackSelectionActions,
} from '@/lib/trackSelection';

const a: SelectedEntity = { id: 'a1', type: 'flight' };
const b: SelectedEntity = { id: 'b2', type: 'ship' };
const c: SelectedEntity = { id: 'c3', type: 'uav' };

describe('track selection', () => {
  it('sets the primary without touching the secondary', () => {
    const state = setPrimary(setSecondary(EMPTY_SELECTION, b), a);
    expect(state).toEqual({ primary: a, secondary: b });
  });

  it('sets the secondary without touching the primary', () => {
    const state = setSecondary(setPrimary(EMPTY_SELECTION, a), b);
    expect(state).toEqual({ primary: a, secondary: b });
  });

  it('clears a selected primary when it is toggled again', () => {
    const state = togglePrimary(setPrimary(EMPTY_SELECTION, a), a);
    expect(state.primary).toBeNull();
  });

  it('clears a selected secondary when it is toggled again', () => {
    const state = toggleSecondary(setSecondary(EMPTY_SELECTION, b), b);
    expect(state.secondary).toBeNull();
  });

  it('replaces the primary when a different track is chosen', () => {
    const state = togglePrimary({ primary: a, secondary: b }, c);
    expect(state).toEqual({ primary: c, secondary: b });
  });

  it('replaces the secondary when a different track is chosen', () => {
    const state = toggleSecondary({ primary: a, secondary: b }, c);
    expect(state).toEqual({ primary: a, secondary: c });
  });

  it('moves a track out of the other slot when it is chosen', () => {
    expect(setPrimary({ primary: a, secondary: b }, b)).toEqual({ primary: b, secondary: null });
    expect(setSecondary({ primary: a, secondary: b }, a)).toEqual({ primary: null, secondary: a });
  });

  it('swaps primary and secondary', () => {
    expect(swapSelection({ primary: a, secondary: b })).toEqual({ primary: b, secondary: a });
  });

  it('does not swap unless both are selected', () => {
    const only = { primary: a, secondary: null };
    expect(swapSelection(only)).toBe(only);
  });

  it('clears the primary first and then the secondary', () => {
    const first = clearSelection({ primary: a, secondary: b });
    expect(first).toEqual({ primary: null, secondary: b });
    expect(clearSelection(first)).toEqual(EMPTY_SELECTION);
  });

  it('keeps single-select behavior when only the primary is used', () => {
    let state = setPrimary(EMPTY_SELECTION, a);
    state = setPrimary(state, b);
    expect(state).toEqual({ primary: b, secondary: null });
    expect(setPrimary(state, null)).toEqual(EMPTY_SELECTION);
  });

  it('matches tracks by type and stringified id', () => {
    expect(sameTrack({ id: 1, type: 'ship' }, { id: '1', type: 'ship' })).toBe(true);
    expect(sameTrack({ id: 1, type: 'ship' }, { id: 1, type: 'flight' })).toBe(false);
    expect(sameTrack(null, a)).toBe(false);
  });

  it('builds an entity from a clicked feature and rejects clusters', () => {
    expect(entityFromFeature({ properties: { id: 'x', type: 'ship', name: 'N' } })).toMatchObject({
      id: 'x',
      type: 'ship',
      name: 'N',
    });
    expect(entityFromFeature({ properties: { id: 'x', type: 'ship', cluster: true } })).toBeNull();
    expect(entityFromFeature({ properties: { type: 'ship' } })).toBeNull();
    expect(entityFromFeature(null)).toBeNull();
  });
});

describe('track selection store', () => {
  beforeEach(() => resetTrackSelection());

  it('exposes one shared state through the actions', () => {
    trackSelectionActions.setPrimary(a);
    trackSelectionActions.toggleSecondary(b);
    expect(getTrackSelection()).toEqual({ primary: a, secondary: b });
    trackSelectionActions.swap();
    expect(getTrackSelection()).toEqual({ primary: b, secondary: a });
    trackSelectionActions.clear();
    trackSelectionActions.clear();
    expect(getTrackSelection()).toEqual(EMPTY_SELECTION);
  });
});

describe('track selection persistence', () => {
  const data = {
    commercial_flights: [{ icao24: 'a1', lat: 1, lng: 2 }],
    ships: [{ mmsi: 'b2', lat: 3, lng: 4 }],
  } as unknown as DashboardData;
  const stored = (value: unknown) =>
    window.localStorage.setItem(TRACK_SELECTION_STORAGE_KEY, JSON.stringify(value));
  const readStored = () =>
    JSON.parse(window.localStorage.getItem(TRACK_SELECTION_STORAGE_KEY) as string);

  beforeEach(() => {
    window.localStorage.clear();
    resetTrackSelection();
  });

  it('saves only the track ids', () => {
    trackSelectionActions.setPrimary({ ...a, name: 'x', extra: { big: 1 } });
    trackSelectionActions.setSecondary(b);
    expect(readStored()).toEqual({
      primary: { id: 'a1', type: 'flight' },
      secondary: { id: 'b2', type: 'ship' },
    });
  });

  it('restores saved tracks the backend still reports', () => {
    stored({ primary: { id: 'a1', type: 'flight' }, secondary: { id: 'b2', type: 'ship' } });
    restoreTrackSelection(data, true);
    expect(getTrackSelection()).toEqual({ primary: a, secondary: b });
  });

  it('drops a saved track the backend no longer reports', () => {
    stored({ primary: { id: 'gone', type: 'flight' }, secondary: { id: 'b2', type: 'ship' } });
    restoreTrackSelection(data, true);
    expect(getTrackSelection()).toEqual({ primary: null, secondary: b });
    expect(readStored().primary).toBeNull();
  });

  it('waits for late data before dropping a saved track', () => {
    stored({ primary: { id: 'a1', type: 'flight' }, secondary: { id: 'b2', type: 'ship' } });
    restoreTrackSelection({ commercial_flights: data.commercial_flights } as DashboardData, false);
    expect(getTrackSelection()).toEqual({ primary: a, secondary: null });
    expect(readStored().secondary).toEqual({ id: 'b2', type: 'ship' });
    restoreTrackSelection(data, false);
    expect(getTrackSelection()).toEqual({ primary: a, secondary: b });
  });

  it('keeps a selection the user made before the data arrived', () => {
    stored({ primary: { id: 'a1', type: 'flight' }, secondary: null });
    trackSelectionActions.setPrimary(b);
    restoreTrackSelection(data, true);
    expect(getTrackSelection()).toEqual({ primary: b, secondary: null });
  });
});
