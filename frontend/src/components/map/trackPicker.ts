import type * as GeoJSON from 'geojson';

export const DEFAULT_HIT_RADIUS_PX = 14;

export const HIT_RADIUS_PX: Record<string, number> = {
  'ships-layer': 20,
  'ships-clusters-layer': 24,
  'carriers-layer': 20,
  'satellites-layer': 20,
  'cctv-layer': 18,
  'cctv-clusters': 22,
  'kiwisdr-layer': 18,
  'kiwisdr-clusters': 22,
  'psk-reporter-layer': 18,
  'psk-reporter-clusters': 22,
  'satnogs-layer': 18,
  'satnogs-clusters': 22,
  'tinygs-layer': 18,
  'scanner-layer': 18,
  'scanner-clusters': 22,
  'eq-clusters-layer': 22,
  'datacenters-clusters': 22,
  'power-plants-clusters': 22,
  'firms-clusters': 22,
  'air-quality-clusters': 22,
  'crowdthreat-clusters': 22,
};

export type PickPoint = { x: number; y: number };

export type PickableFeature = {
  layer?: { id?: string };
  geometry: GeoJSON.Geometry;
  properties?: Record<string, unknown> | null;
};

export function hitRadiusFor(layerId: string | undefined): number {
  if (!layerId) return DEFAULT_HIT_RADIUS_PX;
  return HIT_RADIUS_PX[layerId] ?? DEFAULT_HIT_RADIUS_PX;
}

export function maxHitRadius(layerIds: readonly string[]): number {
  let max = DEFAULT_HIT_RADIUS_PX;
  for (const id of layerIds) max = Math.max(max, hitRadiusFor(id));
  return max;
}

export function pickNearestFeature<F extends PickableFeature>(
  features: readonly F[],
  point: PickPoint,
  project: (lngLat: [number, number]) => PickPoint,
): { feature: F; distance: number } | null {
  let best: { feature: F; distance: number } | null = null;
  for (const feature of features) {
    if (feature.geometry.type !== 'Point') continue;
    const [lng, lat] = feature.geometry.coordinates;
    const screen = project([lng, lat]);
    const distance = Math.hypot(screen.x - point.x, screen.y - point.y);
    if (distance > hitRadiusFor(feature.layer?.id)) continue;
    if (!best || distance < best.distance) best = { feature, distance };
  }
  return best;
}

export function isBlankMapClick(hits: ReadonlyArray<unknown> | null | undefined): boolean {
  return !hits || hits.length === 0;
}

export function pickFeaturesWithin<F extends PickableFeature>(
  features: readonly F[],
  point: PickPoint,
  project: (lngLat: [number, number]) => PickPoint,
): F[] {
  const hits: { feature: F; distance: number }[] = [];
  for (const feature of features) {
    if (feature.geometry.type !== 'Point') continue;
    const [lng, lat] = feature.geometry.coordinates;
    const screen = project([lng, lat]);
    const distance = Math.hypot(screen.x - point.x, screen.y - point.y);
    if (distance > hitRadiusFor(feature.layer?.id)) continue;
    hits.push({ feature, distance });
  }
  hits.sort((a, b) => a.distance - b.distance);
  return hits.map((h) => h.feature);
}
