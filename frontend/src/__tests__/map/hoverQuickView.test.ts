import { describe, expect, it } from 'vitest';
import { HOVER_ROW_CAP, hoverRowText, summarizeHover } from '@/components/map/hoverQuickView';
import { pickFeaturesWithin, type PickableFeature } from '@/components/map/trackPicker';

const project = ([lng, lat]: [number, number]) => ({ x: lng, y: lat });

function feature(layer: string, x: number, y: number, props: Record<string, unknown>): PickableFeature {
  return { layer: { id: layer }, geometry: { type: 'Point', coordinates: [x, y] }, properties: props };
}

describe('pickFeaturesWithin', () => {
  it('returns every point inside its radius, nearest first', () => {
    const features = [
      feature('ships-layer', 10, 0, { id: 'far' }),
      feature('ships-layer', 2, 0, { id: 'near' }),
      feature('ships-layer', 500, 0, { id: 'outside' }),
    ];
    const hits = pickFeaturesWithin(features, { x: 0, y: 0 }, project);
    expect(hits.map((h) => h.properties?.id)).toEqual(['near', 'far']);
  });
});

describe('summarizeHover', () => {
  it('returns null with nothing under the cursor', () => {
    expect(summarizeHover([])).toBeNull();
  });

  it('shows type and id as given by the data', () => {
    const summary = summarizeHover([feature('ships-layer', 0, 0, { type: 'ship', id: '123' })]);
    expect(summary?.rows.map(hoverRowText)).toEqual(['ship 123']);
  });

  it('caps rows and reports the overflow', () => {
    const many = Array.from({ length: 11 }, (_, i) =>
      feature('ships-layer', i, 0, { type: 'ship', id: String(i) }),
    );
    const summary = summarizeHover(many);
    expect(summary?.rows).toHaveLength(HOVER_ROW_CAP);
    expect(summary?.more).toBe(3);
  });

  it('collapses a cluster to one row and drops duplicates', () => {
    const summary = summarizeHover([
      feature('ships-clusters-layer', 0, 0, { cluster: true, point_count: 5, cluster_id: 1 }),
      feature('ships-layer', 0, 0, { type: 'ship', id: 'a' }),
      feature('ships-layer', 0, 0, { type: 'ship', id: 'a' }),
    ]);
    expect(summary?.rows.map(hoverRowText)).toEqual(['5 items, click to zoom', 'ship a']);
  });
});
