import { describe, expect, it } from 'vitest';
import { labelsThatFit } from '@/components/map/tinygsGlobeNames';

describe('purple satellite names on the globe', () => {
  it('writes a name only where it does not cover one already written', () => {
    expect(
      labelsThatFit([
        { x: 100, y: 100, w: 60 },
        { x: 120, y: 105, w: 60 },
        { x: 100, y: 130, w: 60 },
        { x: 180, y: 100, w: 60 },
      ]),
    ).toEqual([true, false, true, true]);
  });
});
