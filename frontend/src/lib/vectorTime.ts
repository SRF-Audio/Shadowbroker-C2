import { useCallback, useSyncExternalStore } from 'react';

export const VECTOR_MINUTES_STORAGE_KEY = 'sb.vectorMinutes';

export const VECTOR_MINUTES_OPTIONS = [1, 2, 5] as const;

export type VectorMinutes = (typeof VECTOR_MINUTES_OPTIONS)[number];

export const DEFAULT_VECTOR_MINUTES: VectorMinutes = 5;

export function parseVectorMinutes(raw: string | null): VectorMinutes {
  const value = Number(raw);
  return VECTOR_MINUTES_OPTIONS.find((option) => option === value) ?? DEFAULT_VECTOR_MINUTES;
}

export function nextVectorMinutes(minutes: VectorMinutes): VectorMinutes {
  const index = VECTOR_MINUTES_OPTIONS.indexOf(minutes);
  return VECTOR_MINUTES_OPTIONS[(index + 1) % VECTOR_MINUTES_OPTIONS.length];
}

const listeners = new Set<() => void>();

export function readVectorMinutes(): VectorMinutes {
  try {
    return parseVectorMinutes(window.localStorage.getItem(VECTOR_MINUTES_STORAGE_KEY));
  } catch {
    return DEFAULT_VECTOR_MINUTES;
  }
}

export function writeVectorMinutes(minutes: VectorMinutes): void {
  try {
    window.localStorage.setItem(VECTOR_MINUTES_STORAGE_KEY, String(minutes));
  } catch {
    return;
  } finally {
    listeners.forEach((listener) => listener());
  }
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  const onStorage = (event: StorageEvent) => {
    if (event.key === VECTOR_MINUTES_STORAGE_KEY) listener();
  };
  window.addEventListener('storage', onStorage);
  return () => {
    listeners.delete(listener);
    window.removeEventListener('storage', onStorage);
  };
}

export function useVectorMinutes(): [VectorMinutes, () => void] {
  const minutes = useSyncExternalStore(subscribe, readVectorMinutes, () => DEFAULT_VECTOR_MINUTES);
  const cycle = useCallback(() => {
    writeVectorMinutes(nextVectorMinutes(readVectorMinutes()));
  }, []);
  return [minutes, cycle];
}
