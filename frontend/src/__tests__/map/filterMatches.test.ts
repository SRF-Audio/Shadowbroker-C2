import { describe, expect, it } from 'vitest';
import type * as GeoJSON from 'geojson';
import {
  boundsOfPoints,
  clampFitZoom,
  computeFilterMatches,
  EMPTY_FILTER_MATCHES,
  highlightCollection,
  nextFitBounds,
  type FilterMatches,
} from '@/components/map/filterMatches';
import { applyDynamicLayerInterp } from '@/components/map/applyDynamicLayerInterp';

const point = (lng: number, lat: number, props: Record<string, unknown> = {}): GeoJSON.Feature => ({
  type: 'Feature',
  properties: { id: 'x', iconId: 'icon', ...props },
  geometry: { type: 'Point', coordinates: [lng, lat] },
});

const fc = (...features: GeoJSON.Feature[]): GeoJSON.FeatureCollection => ({
  type: 'FeatureCollection',
  features,
});

describe('boundsOfPoints', () => {
  it('returns west, south, east, north of the matches', () => {
    expect(
      boundsOfPoints([
        { lat: 10, lng: -20 },
        { lat: 40, lng: 30 },
        { lat: -5, lng: 5 },
      ]),
    ).toEqual([-20, -5, 30, 40]);
  });

  it('returns null when nothing matches', () => {
    expect(boundsOfPoints([])).toBeNull();
  });

  it('ignores points without finite coordinates', () => {
    expect(
      boundsOfPoints([
        { lat: Number.NaN, lng: 1 },
        { lat: 2, lng: 3 },
      ]),
    ).toEqual([3, 2, 3, 2]);
  });
});

describe('highlightCollection', () => {
  it('merges the points of every matched layer and keeps only motion properties', () => {
    const merged = highlightCollection([
      fc(point(1, 2, { baseLat: 2, baseLng: 1, spd: 300, hdg: 90, alt: 30000, ts: 1700000000, kind: 'flight' })),
      null,
      fc(point(3, 4, { baseLat: 4, baseLng: 3, kind: 'ship' })),
    ]);
    expect(merged?.features).toHaveLength(2);
    expect(merged?.features[0].properties).toEqual({
      baseLat: 2,
      baseLng: 1,
      spd: 300,
      hdg: 90,
      alt: 30000,
      ts: 1700000000,
      kind: 'flight',
    });
    expect(merged?.features[1].geometry).toEqual({ type: 'Point', coordinates: [3, 4] });
  });

  it('places the ring where the icon is drawn when the report is older than the fetch', () => {
    const props = { baseLat: 10, baseLng: 20, spd: 450, hdg: 90, alt: 30000, ts: 1700000000, kind: 'flight' };
    const icon = fc(point(20, 10, props));
    const ring = highlightCollection([icon]);
    const nowMs = 1700000000_000 + 90_000;
    const layers = (collection: GeoJSON.FeatureCollection | null) =>
      ({ filterMatches: { revision: 1, bounds: null, geojson: collection } }) as never;
    const drawn = applyDynamicLayerInterp(layers(ring), 2, nowMs) as unknown as {
      filterMatches: { geojson: GeoJSON.FeatureCollection };
    };
    const iconDrawn = applyDynamicLayerInterp(layers(icon), 2, nowMs) as unknown as {
      filterMatches: { geojson: GeoJSON.FeatureCollection };
    };
    expect(drawn.filterMatches.geojson.features[0].geometry).toEqual(
      iconDrawn.filterMatches.geojson.features[0].geometry,
    );
  });

  it('is null when no layer has matches', () => {
    expect(highlightCollection([null, fc()])).toBeNull();
  });
});

describe('clampFitZoom', () => {
  const config = { min_zoom: 3, max_zoom: 9 };

  it('caps a world-spanning fit at the minimum zoom', () => {
    expect(clampFitZoom(0.4, config)).toBe(3);
  });

  it('caps a single-track fit at the maximum zoom', () => {
    expect(clampFitZoom(22, config)).toBe(9);
  });

  it('keeps a zoom inside the range', () => {
    expect(clampFitZoom(5.5, config)).toBe(5.5);
  });
});

describe('nextFitBounds', () => {
  const matches = (revision: number, bounds: FilterMatches['bounds']): FilterMatches => ({
    revision,
    bounds,
    geojson: null,
  });

  it('fits once when the result for the requested filter change arrives', () => {
    expect(
      nextFitBounds({
        requestedRevision: 2,
        fittedRevision: 1,
        matches: matches(2, [0, 0, 10, 10]),
      }),
    ).toEqual({ settled: true, bounds: [0, 0, 10, 10] });
  });

  it('does not move the map when the filter matches nothing', () => {
    expect(
      nextFitBounds({ requestedRevision: 2, fittedRevision: 1, matches: matches(2, null) }),
    ).toEqual({ settled: true, bounds: null });
  });

  it('does not fit again when live data refreshes the same filter', () => {
    expect(
      nextFitBounds({
        requestedRevision: 2,
        fittedRevision: 2,
        matches: matches(2, [5, 5, 6, 6]),
      }),
    ).toEqual({ settled: false, bounds: null });
  });

  it('waits for a result computed for the new filter, not the previous one', () => {
    expect(
      nextFitBounds({
        requestedRevision: 3,
        fittedRevision: 2,
        matches: matches(2, [0, 0, 1, 1]),
      }),
    ).toEqual({ settled: false, bounds: null });
  });

  it('never fits for filters restored from saved state on load', () => {
    expect(
      nextFitBounds({
        requestedRevision: 0,
        fittedRevision: 0,
        matches: matches(0, [0, 0, 1, 1]),
      }),
    ).toEqual({ settled: false, bounds: null });
  });
});

describe('applyDynamicLayerInterp', () => {
  it('moves the highlight with the track it marks', () => {
    const base = {
      commercialFlightsGeoJSON: null,
      privateFlightsGeoJSON: null,
      privateJetsGeoJSON: null,
      militaryFlightsGeoJSON: null,
      trackedFlightsGeoJSON: null,
      shipsGeoJSON: null,
      meshtasticGeoJSON: null,
      aprsGeoJSON: null,
    };
    const moving = point(0, 0, { baseLat: 0, baseLng: 0, spd: 480, hdg: 90, alt: 30000, kind: 'flight' });
    const result = applyDynamicLayerInterp(
      { ...base, filterMatches: { revision: 1, bounds: [0, 0, 0, 0], geojson: fc(moving) } },
      60,
    );
    const moved = result.filterMatches.geojson?.features[0].geometry as GeoJSON.Point;
    expect(moved.coordinates[0]).toBeGreaterThan(0);
    expect(result.filterMatches.revision).toBe(1);
    expect(EMPTY_FILTER_MATCHES.geojson).toBeNull();
  });
});

describe('computeFilterMatches', () => {
  const flights = {
    filtered: true,
    layerOn: true,
    items: [
      { lat: 10, lng: 20 },
      { lat: 30, lng: 40 },
    ],
    collection: fc(point(20, 10), point(40, 30)),
  };
  const ships = {
    filtered: false,
    layerOn: true,
    items: [{ lat: -60, lng: -170 }],
    collection: fc(point(-170, -60)),
  };

  it('covers only the layers a filter was set on', () => {
    const result = computeFilterMatches(4, [flights, ships]);
    expect(result.revision).toBe(4);
    expect(result.bounds).toEqual([20, 10, 40, 30]);
    expect(result.geojson?.features).toHaveLength(2);
  });

  it('has no bounds when the filter leaves no track', () => {
    const result = computeFilterMatches(5, [{ ...flights, items: [], collection: null }]);
    expect(result).toEqual({ revision: 5, bounds: null, geojson: null });
  });

  it('ignores a filtered layer that is switched off', () => {
    expect(computeFilterMatches(6, [{ ...flights, layerOn: false }]).bounds).toBeNull();
  });

  it('has nothing to emphasize when no filter is set', () => {
    expect(computeFilterMatches(7, [{ ...flights, filtered: false }, ships])).toEqual({
      revision: 7,
      bounds: null,
      geojson: null,
    });
  });
});
