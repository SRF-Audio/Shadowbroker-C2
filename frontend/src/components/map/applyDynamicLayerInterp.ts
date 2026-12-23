import type * as GeoJSON from 'geojson';
import { interpolatePosition } from '@/utils/positioning';
import type { DynamicMapLayersResult } from '@/components/map/dynamicMapLayers.worker';
import { MAX_INTERP_SECONDS } from '@/lib/constants';
import { trackAgeSeconds } from '@/lib/trackAge';

type InterpProps = {
  baseLat?: number;
  baseLng?: number;
  spd?: number | null;
  hdg?: number | null;
  alt?: number | null;
  ts?: number | null;
  kind?: 'flight' | 'ship';
};

function interpCoords(
  props: InterpProps,
  fallbackSeconds: number,
  nowMs: number,
): [number, number] | null {
  const lat = props.baseLat;
  const lng = props.baseLng;
  if (typeof lat !== 'number' || typeof lng !== 'number') return null;
  const spd = props.spd;
  if (!spd || spd <= 0) return [lng, lat];
  const dtSeconds = trackAgeSeconds(props.ts, nowMs, fallbackSeconds);
  if (dtSeconds <= 0) return [lng, lat];

  if (props.kind === 'flight') {
    if (props.alt != null && props.alt <= 100) return [lng, lat];
    if (dtSeconds < 1) return [lng, lat];
  }

  const heading = props.hdg || 0;
  const [newLat, newLng] = interpolatePosition(
    lat,
    lng,
    heading,
    spd,
    dtSeconds,
    0,
    MAX_INTERP_SECONDS,
  );
  return [newLng, newLat];
}

function applyInterpToCollection(
  fc: GeoJSON.FeatureCollection | null,
  fallbackSeconds: number,
  nowMs: number,
): GeoJSON.FeatureCollection | null {
  if (!fc?.features?.length) return fc;

  let changed = false;
  const features = fc.features.map((feature) => {
    const props = (feature.properties || {}) as InterpProps;
    if (props.baseLat == null || props.baseLng == null) return feature;
    if (!props.spd || props.spd <= 0) return feature;

    const coords = interpCoords(props, fallbackSeconds, nowMs);
    if (!coords) return feature;

    const geom = feature.geometry;
    if (!geom || geom.type !== 'Point') return feature;
    const [oldLng, oldLat] = geom.coordinates;
    if (oldLng === coords[0] && oldLat === coords[1]) return feature;

    changed = true;
    return {
      ...feature,
      geometry: {
        type: 'Point' as const,
        coordinates: coords,
      },
    };
  });

  if (!changed) return fc;
  return { type: 'FeatureCollection', features };
}

/**
 * Re-apply dead-reckoning between backend polls without rebuilding layer
 * FeatureCollections in the dynamic map worker.
 *
 * Expects features stamped with baseLat/baseLng/spd/hdg(/alt/kind) by the worker.
 */
export function applyDynamicLayerInterp(
  layers: DynamicMapLayersResult,
  fallbackSeconds: number,
  nowMs: number = Date.now(),
): DynamicMapLayersResult {
  return {
    commercialFlightsGeoJSON: applyInterpToCollection(layers.commercialFlightsGeoJSON, fallbackSeconds, nowMs),
    privateFlightsGeoJSON: applyInterpToCollection(layers.privateFlightsGeoJSON, fallbackSeconds, nowMs),
    privateJetsGeoJSON: applyInterpToCollection(layers.privateJetsGeoJSON, fallbackSeconds, nowMs),
    militaryFlightsGeoJSON: applyInterpToCollection(layers.militaryFlightsGeoJSON, fallbackSeconds, nowMs),
    trackedFlightsGeoJSON: applyInterpToCollection(layers.trackedFlightsGeoJSON, fallbackSeconds, nowMs),
    shipsGeoJSON: applyInterpToCollection(layers.shipsGeoJSON, fallbackSeconds, nowMs),
    meshtasticGeoJSON: layers.meshtasticGeoJSON,
    aprsGeoJSON: layers.aprsGeoJSON,
    filterMatches: {
      ...layers.filterMatches,
      geojson: applyInterpToCollection(layers.filterMatches.geojson, fallbackSeconds, nowMs),
    },
  };
}
