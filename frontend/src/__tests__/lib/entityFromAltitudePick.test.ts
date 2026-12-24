import { describe, expect, it } from 'vitest';
import { entityFromAltitudePick } from '@/lib/entityFromAltitudePick';

describe('entityFromAltitudePick', () => {
  it('maps picked model properties to a selectable entity', () => {
    const props = { id: 'abc123', type: 'flight', name: 'DLH4', extra: 1 };
    expect(entityFromAltitudePick(props)).toEqual({
      id: 'abc123',
      type: 'flight',
      name: 'DLH4',
      media_url: undefined,
      extra: props,
    });
  });

  it('falls back to an empty type', () => {
    expect(entityFromAltitudePick({ id: 7 }).type).toBe('');
  });
});
