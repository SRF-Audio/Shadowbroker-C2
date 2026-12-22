import type { Map as MaplibreMap } from 'maplibre-gl';

export function isBehindGlobe(map: MaplibreMap, lng: number, lat: number): boolean {
  if (map.getProjection?.()?.type !== 'globe') return false;
  const back = map.unproject(map.project([lng, lat]));
  const dLat = Math.abs(back.lat - lat);
  let dLng = Math.abs(back.lng - lng) % 360;
  if (dLng > 180) dLng = 360 - dLng;
  return dLat > 0.5 || dLng * Math.cos((lat * Math.PI) / 180) > 0.5;
}
