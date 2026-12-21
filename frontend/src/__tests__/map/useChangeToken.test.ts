import { describe, expect, it } from 'vitest';
import { renderHook } from '@testing-library/react';
import { depsChanged, useChangeToken } from '@/components/map/hooks/useChangeToken';

describe('depsChanged', () => {
  it('treats the first render as changed', () => {
    expect(depsChanged(null, [1])).toBe(true);
  });

  it('is false for identical members and true for a differing member', () => {
    const shared = {};
    expect(depsChanged([1, shared], [1, shared])).toBe(false);
    expect(depsChanged([1, shared], [2, shared])).toBe(true);
    expect(depsChanged([1, shared], [1, {}])).toBe(true);
  });

  it('is true when the length differs', () => {
    expect(depsChanged([1], [1, 2])).toBe(true);
  });
});

describe('useChangeToken', () => {
  it('only advances when a dependency changes', () => {
    const { result, rerender } = renderHook(({ deps }) => useChangeToken(deps), {
      initialProps: { deps: [1, 'a'] as unknown[] },
    });
    const first = result.current;
    rerender({ deps: [1, 'a'] });
    expect(result.current).toBe(first);
    rerender({ deps: [2, 'a'] });
    expect(result.current).toBe(first + 1);
    rerender({ deps: [2, 'a'] });
    expect(result.current).toBe(first + 1);
  });
});
