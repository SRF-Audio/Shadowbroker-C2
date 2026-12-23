import { describe, expect, it } from 'vitest';
import { applyDynamicLayerInterp } from '@/components/map/applyDynamicLayerInterp';
import type { DynamicMapLayersResult } from '@/components/map/dynamicMapLayers.worker';
import { EMPTY_FILTER_MATCHES } from '@/components/map/filterMatches';
import { MAX_INTERP_SECONDS } from '@/lib/constants';

function pointLayer(
  props: Record<string, unknown>,
  coordinates: [number, number],
): GeoJSON.FeatureCollection {
  return {
    type: 'FeatureCollection',
    features: [
      {
        type: 'Feature',
        properties: props,
        geometry: { type: 'Point', coordinates },
      },
    ],
  };
}

describe('applyDynamicLayerInterp', () => {
  it('leaves layers unchanged when dtSeconds is 0', () => {
    const layers: DynamicMapLayersResult = {
      commercialFlightsGeoJSON: pointLayer(
        { kind: 'flight', baseLat: 40, baseLng: -74, spd: 400, hdg: 90, alt: 30000 },
        [-74, 40],
      ),
      privateFlightsGeoJSON: null,
      privateJetsGeoJSON: null,
      militaryFlightsGeoJSON: null,
      trackedFlightsGeoJSON: null,
      shipsGeoJSON: null,
      meshtasticGeoJSON: null,
      aprsGeoJSON: null,
      filterMatches: EMPTY_FILTER_MATCHES,
    };
    expect(applyDynamicLayerInterp(layers, 0)).toStrictEqual(layers);
  });

  it('dead-reckons flight coordinates between polls', () => {
    const layers: DynamicMapLayersResult = {
      commercialFlightsGeoJSON: pointLayer(
        { kind: 'flight', baseLat: 40, baseLng: -74, spd: 400, hdg: 90, alt: 30000 },
        [-74, 40],
      ),
      privateFlightsGeoJSON: null,
      privateJetsGeoJSON: null,
      militaryFlightsGeoJSON: null,
      trackedFlightsGeoJSON: null,
      shipsGeoJSON: null,
      meshtasticGeoJSON: null,
      aprsGeoJSON: null,
      filterMatches: EMPTY_FILTER_MATCHES,
    };
    const next = applyDynamicLayerInterp(layers, 30);
    const coords = next.commercialFlightsGeoJSON?.features[0].geometry;
    expect(coords && coords.type === 'Point' ? coords.coordinates[0] : null).not.toBe(-74);
    expect(coords && coords.type === 'Point' ? coords.coordinates[1] : null).toBeCloseTo(40, 1);
  });

  it('caps dead-reckoning when data is stale (tab hidden overnight)', () => {
    const layer = (): DynamicMapLayersResult => ({
      commercialFlightsGeoJSON: pointLayer(
        { kind: 'flight', baseLat: 40, baseLng: -74, spd: 500, hdg: 90, alt: 35000 },
        [-74, 40],
      ),
      privateFlightsGeoJSON: null,
      privateJetsGeoJSON: null,
      militaryFlightsGeoJSON: null,
      trackedFlightsGeoJSON: null,
      shipsGeoJSON: null,
      meshtasticGeoJSON: null,
      aprsGeoJSON: null,
      filterMatches: EMPTY_FILTER_MATCHES,
    });
    const lngAt = (dt: number) => {
      const g = applyDynamicLayerInterp(layer(), dt).commercialFlightsGeoJSON?.features[0].geometry;
      return g && g.type === 'Point' ? g.coordinates[0] : NaN;
    };
    const eightHours = lngAt(8 * 3600);
    // Same position as at the cap: no further drift however stale the data is.
    expect(eightHours).toBeCloseTo(lngAt(MAX_INTERP_SECONDS), 9);
    // 500 kt for 180 s ≈ 25 nm ≈ 0.54° of longitude at 40°N — not thousands of miles.
    expect(eightHours - -74).toBeGreaterThan(0.3);
    expect(eightHours - -74).toBeLessThan(0.7);
  });

  it('does not move grounded flights', () => {
    const layers: DynamicMapLayersResult = {
      commercialFlightsGeoJSON: pointLayer(
        { kind: 'flight', baseLat: 40, baseLng: -74, spd: 20, hdg: 90, alt: 50 },
        [-74, 40],
      ),
      privateFlightsGeoJSON: null,
      privateJetsGeoJSON: null,
      militaryFlightsGeoJSON: null,
      trackedFlightsGeoJSON: null,
      shipsGeoJSON: null,
      meshtasticGeoJSON: null,
      aprsGeoJSON: null,
      filterMatches: EMPTY_FILTER_MATCHES,
    };
    const next = applyDynamicLayerInterp(layers, 30);
    expect(next.commercialFlightsGeoJSON).toBe(layers.commercialFlightsGeoJSON);
  });

  describe('own observation time', () => {
    const now = 1_700_000_000_000;
    const layersWith = (
      kind: 'flight' | 'ship',
      props: Record<string, unknown>,
    ): DynamicMapLayersResult => {
      const fc = pointLayer({ kind, baseLat: 40, baseLng: -74, hdg: 90, ...props }, [-74, 40]);
      return {
        commercialFlightsGeoJSON: kind === 'flight' ? fc : null,
        privateFlightsGeoJSON: null,
        privateJetsGeoJSON: null,
        militaryFlightsGeoJSON: null,
        trackedFlightsGeoJSON: null,
        shipsGeoJSON: kind === 'ship' ? fc : null,
        meshtasticGeoJSON: null,
        aprsGeoJSON: null,
        filterMatches: EMPTY_FILTER_MATCHES,
      };
    };
    const lngOf = (fc: GeoJSON.FeatureCollection | null | undefined) => {
      const g = fc?.features[0].geometry;
      return g && g.type === 'Point' ? g.coordinates[0] : NaN;
    };

    it('moves a flight by the age of its own position even right after a refresh', () => {
      const layers = layersWith('flight', { spd: 400, alt: 30000, ts: now / 1000 - 60 });
      const fresh = applyDynamicLayerInterp(layersWith('flight', { spd: 400, alt: 30000 }), 0, now);
      const aged = applyDynamicLayerInterp(layers, 0, now);
      expect(lngOf(fresh.commercialFlightsGeoJSON)).toBe(-74);
      expect(lngOf(aged.commercialFlightsGeoJSON)).toBeGreaterThan(-74);
    });

    it('ignores the shared clock when the position time is known', () => {
      const ts = now / 1000 - 20;
      const early = applyDynamicLayerInterp(layersWith('flight', { spd: 400, alt: 30000, ts }), 2, now);
      const late = applyDynamicLayerInterp(layersWith('flight', { spd: 400, alt: 30000, ts }), 14, now);
      expect(lngOf(early.commercialFlightsGeoJSON)).toBe(lngOf(late.commercialFlightsGeoJSON));
    });

    it('moves two ships of different ages independently', () => {
      const older = applyDynamicLayerInterp(layersWith('ship', { spd: 20, ts: now / 1000 - 90 }), 5, now);
      const newer = applyDynamicLayerInterp(layersWith('ship', { spd: 20, ts: now / 1000 - 10 }), 5, now);
      expect(lngOf(older.shipsGeoJSON) - -74).toBeGreaterThan((lngOf(newer.shipsGeoJSON) - -74) * 5);
    });

    it('falls back to the shared clock when the position time is missing or in the future', () => {
      const missing = applyDynamicLayerInterp(layersWith('ship', { spd: 20, ts: null }), 30, now);
      const future = applyDynamicLayerInterp(layersWith('ship', { spd: 20, ts: now / 1000 + 120 }), 30, now);
      expect(lngOf(missing.shipsGeoJSON)).toBeGreaterThan(-74);
      expect(lngOf(future.shipsGeoJSON)).toBe(lngOf(missing.shipsGeoJSON));
    });
  });
});
