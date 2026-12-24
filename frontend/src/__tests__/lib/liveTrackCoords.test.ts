import { describe, expect, it } from 'vitest';
import { liveTrackCoords } from '@/lib/liveTrackCoords';

const sources = (isPrimary: boolean) => ({
  isGlobe: true,
  isPrimary,
  drawn: () => [10, 20] as [number, number],
  interpFlight: (e: { lng?: number | null; lat?: number | null }) => [e.lng as number, e.lat as number] as [number, number],
  interpShip: () => null,
});

describe('liveTrackCoords on the globe', () => {
  it('uses the drawn position for the primary track', () => {
    expect(liveTrackCoords({ lat: 1, lng: 2 }, 'flight', sources(true))).toEqual([10, 20]);
  });

  it('keeps a secondary track of the same type at its own position', () => {
    expect(liveTrackCoords({ lat: 1, lng: 2 }, 'flight', sources(false))).toEqual([2, 1]);
  });

  it('returns null without coordinates', () => {
    expect(liveTrackCoords({ lat: null, lng: 2 }, 'flight', sources(true))).toBeNull();
  });

  it('uses the ship interpolation for ships and the raw position for other types', () => {
    const ship = { ...sources(false), interpShip: () => [7, 8] as [number, number] };
    expect(liveTrackCoords({ lat: 1, lng: 2 }, 'ship', ship)).toEqual([7, 8]);
    expect(liveTrackCoords({ lat: 1, lng: 2 }, 'earthquake', ship)).toEqual([2, 1]);
  });
});
