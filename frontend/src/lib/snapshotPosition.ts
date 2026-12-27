const MOTION_KEY = /^(speed|sog|cog|course|heading)/i;

type PointGeometry = { type?: string; coordinates?: unknown } | null | undefined;

export function snapshotPosition(
  geometry: PointGeometry,
  props: Record<string, unknown> | null | undefined,
): [number, number] | null {
  if (!geometry || geometry.type !== 'Point' || !Array.isArray(geometry.coordinates)) return null;
  const lng = Number(geometry.coordinates[0]);
  const lat = Number(geometry.coordinates[1]);
  if (!Number.isFinite(lng) || !Number.isFinite(lat)) return null;
  const moves = Object.entries(props ?? {}).some(
    ([key, value]) => MOTION_KEY.test(key) && value !== null && value !== '' && Number.isFinite(Number(value)),
  );
  return moves ? null : [lng, lat];
}
