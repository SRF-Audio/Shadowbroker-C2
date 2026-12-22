import { useCallback, useSyncExternalStore } from 'react';

export const VECTOR_TIP_STORAGE_KEY = 'sb.vectorTipLabel';

const listeners = new Set<() => void>();

export function readVectorTip(): boolean {
  try {
    return window.localStorage.getItem(VECTOR_TIP_STORAGE_KEY) !== 'off';
  } catch {
    return true;
  }
}

export function writeVectorTip(enabled: boolean): void {
  try {
    window.localStorage.setItem(VECTOR_TIP_STORAGE_KEY, enabled ? 'on' : 'off');
  } catch {
    return;
  } finally {
    listeners.forEach((listener) => listener());
  }
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  const onStorage = (event: StorageEvent) => {
    if (event.key === VECTOR_TIP_STORAGE_KEY) listener();
  };
  window.addEventListener('storage', onStorage);
  return () => {
    listeners.delete(listener);
    window.removeEventListener('storage', onStorage);
  };
}

export function useVectorTip(): [boolean, () => void] {
  const enabled = useSyncExternalStore(subscribe, readVectorTip, () => true);
  const toggle = useCallback(() => {
    writeVectorTip(!readVectorTip());
  }, []);
  return [enabled, toggle];
}
