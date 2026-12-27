import type * as GeoJSON from 'geojson';

export type MatchBounds = [number, number, number, number];

export type FilterMatches = {
  revision: number;
  bounds: MatchBounds | null;
  geojson: GeoJSON.FeatureCollection | null;
};

export const EMPTY_FILTER_MATCHES: FilterMatches = { revision: 0, bounds: null, geojson: null };

type LatLng = { lat: number; lng: number };

export function boundsOfPoints(points: Iterable<LatLng>): MatchBounds | null {
  let west = Infinity;
  let south = Infinity;
  let east = -Infinity;
  let north = -Infinity;
  for (const { lat, lng } of points) {
    if (!Number.isFinite(lat) || !Number.isFinite(lng)) continue;
    if (lng < west) west = lng;
    if (lng > east) east = lng;
    if (lat < south) south = lat;
    if (lat > north) north = lat;
  }
  return west > east ? null : [west, south, east, north];
}

export function highlightCollection(
  collections: Array<GeoJSON.FeatureCollection | null>,
): GeoJSON.FeatureCollection | null {
  const features: GeoJSON.Feature[] = [];
  for (const collection of collections) {
    for (const feature of collection?.features ?? []) {
      if (feature.geometry?.type !== 'Point') continue;
      const { baseLat, baseLng, spd, hdg, alt, ts, kind } = (feature.properties ?? {}) as Record<
        string,
        unknown
      >;
      features.push({
        type: 'Feature',
        properties: { baseLat, baseLng, spd, hdg, alt, ts, kind },
        geometry: feature.geometry,
      });
    }
  }
  return features.length ? { type: 'FeatureCollection', features } : null;
}

export type FitCameraConfig = { min_zoom: number; max_zoom: number };

export function clampFitZoom(zoom: number, config: FitCameraConfig): number {
  return Math.min(config.max_zoom, Math.max(config.min_zoom, zoom));
}

export type FitDecision = {
  requestedRevision: number;
  fittedRevision: number;
  matches: FilterMatches;
};

export function nextFitBounds({
  requestedRevision,
  fittedRevision,
  matches,
}: FitDecision): { settled: boolean; bounds: MatchBounds | null } {
  if (requestedRevision === 0 || requestedRevision === fittedRevision) {
    return { settled: false, bounds: null };
  }
  if (matches.revision !== requestedRevision) return { settled: false, bounds: null };
  return { settled: true, bounds: matches.bounds };
}

export type MatchGroup = {
  filtered: boolean;
  layerOn: boolean;
  items: LatLng[] | undefined;
  collection: GeoJSON.FeatureCollection | null;
};

export function computeFilterMatches(revision: number, groups: MatchGroup[]): FilterMatches {
  const active = groups.filter((group) => group.filtered && group.layerOn);
  if (active.length === 0) return { revision, bounds: null, geojson: null };
  return {
    revision,
    bounds: boundsOfPoints(active.flatMap((group) => group.items ?? [])),
    geojson: highlightCollection(active.map((group) => group.collection)),
  };
}
