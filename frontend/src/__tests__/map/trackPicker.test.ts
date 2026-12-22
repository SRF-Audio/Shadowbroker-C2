import { describe, expect, it } from 'vitest';
import {
  DEFAULT_HIT_RADIUS_PX,
  HIT_RADIUS_PX,
  hitRadiusFor,
  isBlankMapClick,
  maxHitRadius,
  pickFeaturesWithin,
  pickNearestFeature,
  type PickableFeature,
} from '@/components/map/trackPicker';

const project = ([lng, lat]: [number, number]) => ({ x: lng, y: lat });

function pointFeature(layerId: string, x: number, y: number, id: string): PickableFeature {
  return {
    layer: { id: layerId },
    geometry: { type: 'Point', coordinates: [x, y] },
    properties: { id },
  };
}

describe('hit radius', () => {
  it('uses a larger radius for vessels, satellites, cameras and receivers than the default', () => {
    for (const id of [
      'ships-layer',
      'satellites-layer',
      'cctv-layer',
      'kiwisdr-layer',
      'psk-reporter-layer',
      'satnogs-layer',
    ]) {
      expect(hitRadiusFor(id)).toBeGreaterThan(DEFAULT_HIT_RADIUS_PX);
    }
  });

  it('falls back to the default for unknown layers', () => {
    expect(hitRadiusFor('commercial-flights-layer')).toBe(DEFAULT_HIT_RADIUS_PX);
    expect(hitRadiusFor(undefined)).toBe(DEFAULT_HIT_RADIUS_PX);
  });

  it('reports the largest radius among the queried layers', () => {
    expect(maxHitRadius(['commercial-flights-layer'])).toBe(DEFAULT_HIT_RADIUS_PX);
    expect(maxHitRadius(['commercial-flights-layer', 'ships-clusters-layer'])).toBe(
      HIT_RADIUS_PX['ships-clusters-layer'],
    );
  });
});

describe('pickNearestFeature', () => {
  it('picks the nearest feature when several fall inside the radius', () => {
    const far = pointFeature('ships-layer', 110, 100, 'far');
    const near = pointFeature('ships-layer', 103, 100, 'near');
    const result = pickNearestFeature([far, near], { x: 100, y: 100 }, project);
    expect(result?.feature.properties?.id).toBe('near');
  });

  it('prefers the nearer track across layers, not the one drawn on top', () => {
    const ship = pointFeature('ships-layer', 105, 100, 'ship');
    const flight = pointFeature('commercial-flights-layer', 101, 100, 'flight');
    const result = pickNearestFeature([ship, flight], { x: 100, y: 100 }, project);
    expect(result?.feature.properties?.id).toBe('flight');
  });

  it('keeps the first feature when two are equally close', () => {
    const a = pointFeature('ships-layer', 105, 100, 'a');
    const b = pointFeature('satellites-layer', 95, 100, 'b');
    const result = pickNearestFeature([a, b], { x: 100, y: 100 }, project);
    expect(result?.feature.properties?.id).toBe('a');
  });

  it('accepts a vessel just inside its radius and rejects one just outside', () => {
    const radius = HIT_RADIUS_PX['ships-layer'];
    const inside = pointFeature('ships-layer', 100 + radius, 100, 'inside');
    const outside = pointFeature('ships-layer', 100 + radius + 1, 100, 'outside');
    expect(pickNearestFeature([inside], { x: 100, y: 100 }, project)?.feature).toBe(inside);
    expect(pickNearestFeature([outside], { x: 100, y: 100 }, project)).toBeNull();
  });

  it('applies the default radius to aircraft so aircraft selection is unchanged', () => {
    const justInside = pointFeature('commercial-flights-layer', 100 + DEFAULT_HIT_RADIUS_PX, 100, 'f');
    const justOutside = pointFeature(
      'commercial-flights-layer',
      100 + DEFAULT_HIT_RADIUS_PX + 1,
      100,
      'g',
    );
    expect(pickNearestFeature([justInside], { x: 100, y: 100 }, project)).not.toBeNull();
    expect(pickNearestFeature([justOutside], { x: 100, y: 100 }, project)).toBeNull();
  });

  it('ignores non-point geometry', () => {
    const polygon: PickableFeature = {
      layer: { id: 'sar-aois-fill' },
      geometry: { type: 'Polygon', coordinates: [[[0, 0], [1, 0], [1, 1], [0, 0]]] },
    };
    expect(pickNearestFeature([polygon], { x: 0, y: 0 }, project)).toBeNull();
  });
});

describe('isBlankMapClick', () => {
  it('is blank only when nothing was hit, so a new track switches selection in one click', () => {
    expect(isBlankMapClick(undefined)).toBe(true);
    expect(isBlankMapClick(null)).toBe(true);
    expect(isBlankMapClick([])).toBe(true);
    expect(isBlankMapClick([{}])).toBe(false);
  });
});

describe('cluster layers', () => {
  it('gives every cluster circle a radius larger than the default', () => {
    for (const id of [
      'eq-clusters-layer',
      'datacenters-clusters',
      'power-plants-clusters',
      'firms-clusters',
      'air-quality-clusters',
      'crowdthreat-clusters',
    ]) {
      expect(hitRadiusFor(id)).toBeGreaterThan(DEFAULT_HIT_RADIUS_PX);
    }
  });
});

describe('pickFeaturesWithin', () => {
  it('returns every point inside its radius, nearest first', () => {
    const at = (x: number, id: string): PickableFeature => ({
      layer: { id: 'ships-layer' },
      geometry: { type: 'Point', coordinates: [x, 0] },
      properties: { id },
    });
    const hits = pickFeaturesWithin([at(10, 'far'), at(2, 'near'), at(500, 'outside')], { x: 0, y: 0 }, project);
    expect(hits.map((h) => h.properties?.id)).toEqual(['near', 'far']);
  });
});
