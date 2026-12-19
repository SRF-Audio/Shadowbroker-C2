import { useSyncExternalStore } from 'react';
import type { SelectedEntity } from '@/types/dashboard';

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
};

export function entityFromFeature(feature: ClickedFeature | null | undefined): SelectedEntity | null {
  const props = feature?.properties;
  if (!props || props.cluster || !props.type || props.id === undefined || props.id === null || props.id === '') {
    return null;
  }
  return {
    id: props.id as string | number,
    type: String(props.type),
    name: props.name as string | undefined,
    media_url: props.media_url as string | undefined,
    extra: props,
  };
}

let current: TrackSelection = EMPTY_SELECTION;
const listeners = new Set<() => void>();

function commit(next: TrackSelection): void {
  if (next === current) return;
  if (next.primary === current.primary && next.secondary === current.secondary) return;
  current = next;
  listeners.forEach((listener) => listener());
}

export function getTrackSelection(): TrackSelection {
  return current;
}

export function resetTrackSelection(): void {
  commit(EMPTY_SELECTION);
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
