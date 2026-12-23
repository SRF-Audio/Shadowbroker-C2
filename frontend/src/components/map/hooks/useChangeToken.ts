import { useRef } from 'react';
import type { DependencyList } from 'react';

export function depsChanged(prev: DependencyList | null, next: DependencyList): boolean {
  if (prev === null || prev.length !== next.length) return true;
  for (let i = 0; i < next.length; i += 1) {
    if (!Object.is(prev[i], next[i])) return true;
  }
  return false;
}

export function useChangeToken(deps: DependencyList): number {
  const prevDeps = useRef<DependencyList | null>(null);
  const token = useRef(0);
  if (depsChanged(prevDeps.current, deps)) {
    prevDeps.current = deps;
    token.current += 1;
  }
  return token.current;
}

export function useLatest<T>(value: T): { readonly current: T } {
  const ref = useRef(value);
  ref.current = value;
  return ref;
}
