import { useSyncExternalStore } from 'react';
import { findSelectedEntity } from '@/components/map/geoJSONBuilders';
import { snapshotPosition } from '@/lib/snapshotPosition';
import type { DashboardData, SelectedEntity } from '@/types/dashboard';

export const TRACK_SELECTION_STORAGE_KEY = 'sb.trackSelection';

type StoredRef = { id: string | number; type: string };
type StoredSelection = { primary: StoredRef | null; secondary: StoredRef | null };

export type TrackSelection = {
  primary: SelectedEntity | null;
  secondary: SelectedEntity | null;
};

export const EMPTY_SELECTION: TrackSelection = { primary: null, secondary: null };

export function sameTrack(a: SelectedEntity | null, b: SelectedEntity | null): boolean {
  if (!a || !b) return false;
  return a.type === b.type && String(a.id) === String(b.id);
}

export function setPrimary(state: TrackSelection, entity: SelectedEntity | null): TrackSelection {
  if (!entity) return { ...state, primary: null };
  return {
    primary: entity,
    secondary: sameTrack(state.secondary, entity) ? null : state.secondary,
  };
}

export function setSecondary(state: TrackSelection, entity: SelectedEntity | null): TrackSelection {
  if (!entity) return { ...state, secondary: null };
  return {
    primary: sameTrack(state.primary, entity) ? null : state.primary,
    secondary: entity,
  };
}

export function togglePrimary(state: TrackSelection, entity: SelectedEntity): TrackSelection {
  return sameTrack(state.primary, entity) ? setPrimary(state, null) : setPrimary(state, entity);
}

export function toggleSecondary(state: TrackSelection, entity: SelectedEntity): TrackSelection {
  return sameTrack(state.secondary, entity) ? setSecondary(state, null) : setSecondary(state, entity);
}

export function swapSelection(state: TrackSelection): TrackSelection {
  if (!state.primary || !state.secondary) return state;
  return { primary: state.secondary, secondary: state.primary };
}

export function clearSelection(state: TrackSelection): TrackSelection {
  if (state.primary) return { ...state, primary: null };
  return { ...state, secondary: null };
}

type ClickedFeature = {
  layer?: { id?: string };
  properties?: Record<string, unknown> | null;
  geometry?: { type?: string; coordinates?: unknown } | null;
};

export function entityFromFeature(feature: ClickedFeature | null | undefined): SelectedEntity | null {
  const props = feature?.properties;
  if (!props || props.cluster || !props.type || props.id === undefined || props.id === null || props.id === '') {
    return null;
  }
  const position = snapshotPosition(feature?.geometry, props);
  return {
    id: props.id as string | number,
    type: String(props.type),
    name: props.name as string | undefined,
    media_url: props.media_url as string | undefined,
    extra: props,
    ...(position ? { position } : {}),
  };
}

let current: TrackSelection = EMPTY_SELECTION;
const listeners = new Set<() => void>();

function toRef(entity: SelectedEntity | null): StoredRef | null {
  return entity ? { id: entity.id, type: entity.type } : null;
}

function readStored(): StoredSelection | null {
  try {
    const raw = window.localStorage.getItem(TRACK_SELECTION_STORAGE_KEY);
    return raw ? (JSON.parse(raw) as StoredSelection) : null;
  } catch {
    return null;
  }
}

function writeStored(state: TrackSelection): void {
  try {
    window.localStorage.setItem(
      TRACK_SELECTION_STORAGE_KEY,
      JSON.stringify({ primary: toRef(state.primary), secondary: toRef(state.secondary) }),
    );
  } catch {
    return;
  }
}

let pending: StoredSelection | null | undefined;

function commit(next: TrackSelection, restoring = false): void {
  if (next === current) return;
  if (next.primary === current.primary && next.secondary === current.secondary) return;
  current = next;
  if (!restoring) pending = null;
  if (!restoring) writeStored(next);
  listeners.forEach((listener) => listener());
}

export function getTrackSelection(): TrackSelection {
  return current;
}

export function resetTrackSelection(): void {
  pending = undefined;
  commit(EMPTY_SELECTION);
  pending = undefined;
}

export function restoreTrackSelection(data: DashboardData | null, loaded: boolean): void {
  if (pending === undefined) pending = readStored();
  if (!pending) return;
  const refs = pending;
  const resolve = (ref: StoredRef | null): SelectedEntity | null =>
    ref && findSelectedEntity(ref, data) ? { id: ref.id, type: ref.type } : null;
  const primary = current.primary ?? resolve(refs.primary);
  const secondary = current.secondary ?? resolve(refs.secondary);
  const done = loaded || ((!refs.primary || primary) && (!refs.secondary || secondary));
  commit({ primary, secondary }, true);
  if (done) {
    pending = null;
    writeStored(current);
  }
}

export const trackSelectionActions = {
  setPrimary: (entity: SelectedEntity | null) => commit(setPrimary(current, entity)),
  setSecondary: (entity: SelectedEntity | null) => commit(setSecondary(current, entity)),
  togglePrimary: (entity: SelectedEntity) => commit(togglePrimary(current, entity)),
  toggleSecondary: (entity: SelectedEntity) => commit(toggleSecondary(current, entity)),
  swap: () => commit(swapSelection(current)),
  clear: () => commit(clearSelection(current)),
};

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

export function useTrackSelection(): TrackSelection {
  return useSyncExternalStore(subscribe, getTrackSelection, () => EMPTY_SELECTION);
}
