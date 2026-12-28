import { describe, expect, it } from 'vitest';
import { trackLabel } from '@/lib/trackLabel';

describe('trackLabel', () => {
  it('prefers the callsign', () => {
    expect(trackLabel({ id: 'a', type: 'flight' }, { callsign: ' KLM1234 ' })).toBe('KLM1234');
  });

  it('falls back to the entity name then other name fields', () => {
    expect(trackLabel({ id: 'a', type: 'ship', name: 'MV Orion' }, {})).toBe('MV Orion');
    expect(trackLabel({ id: 'q1', type: 'earthquake' }, { place: '10 km N of Zeist' })).toBe(
      '10 km N of Zeist',
    );
  });

  it('names an object that has no label by type and id', () => {
    expect(trackLabel({ id: 42, type: 'military_base' }, null)).toBe('military_base 42');
  });

  it('returns empty without an entity', () => {
    expect(trackLabel(null, null)).toBe('');
  });
});
