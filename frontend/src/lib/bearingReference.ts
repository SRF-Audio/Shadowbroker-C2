import { useCallback, useSyncExternalStore } from 'react';

export type BearingReference = 'true' | 'magnetic';

export const BEARING_REFERENCE_STORAGE_KEY = 'sb.bearingReference';

export const DEFAULT_BEARING_REFERENCE: BearingReference = 'true';

const listeners = new Set<() => void>();

export function parseBearingReference(raw: string | null): BearingReference {
  return raw === 'magnetic' ? 'magnetic' : DEFAULT_BEARING_REFERENCE;
}

export function readBearingReference(): BearingReference {
  try {
    return parseBearingReference(window.localStorage.getItem(BEARING_REFERENCE_STORAGE_KEY));
  } catch {
    return DEFAULT_BEARING_REFERENCE;
  }
}

export function writeBearingReference(reference: BearingReference): void {
  try {
    window.localStorage.setItem(BEARING_REFERENCE_STORAGE_KEY, reference);
  } catch {
    return;
  } finally {
    listeners.forEach((listener) => listener());
  }
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  const onStorage = (event: StorageEvent) => {
    if (event.key === BEARING_REFERENCE_STORAGE_KEY) listener();
  };
  window.addEventListener('storage', onStorage);
  return () => {
    listeners.delete(listener);
    window.removeEventListener('storage', onStorage);
  };
}

export function useBearingReference(): [BearingReference, () => void] {
  const reference = useSyncExternalStore(subscribe, readBearingReference, () => DEFAULT_BEARING_REFERENCE);
  const toggle = useCallback(() => {
    writeBearingReference(readBearingReference() === 'true' ? 'magnetic' : 'true');
  }, []);
  return [reference, toggle];
}
