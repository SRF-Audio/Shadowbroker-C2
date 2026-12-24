type Coords = [number, number];
type Positioned = { lat?: number | null; lng?: number | null };

export type LiveCoordsSources<E extends Positioned> = {
  isGlobe: boolean;
  isPrimary: boolean;
  drawn: () => Coords | null | undefined;
  interpFlight: (entity: E) => Coords | null;
  interpShip: (entity: E) => Coords | null;
};

const FLIGHT_TYPES = new Set(['flight', 'private_flight', 'military_flight', 'private_jet', 'tracked_flight', 'uav']);

export function liveTrackCoords<E extends Positioned>(
  entity: E | null | undefined,
  type: string | undefined,
  sources: LiveCoordsSources<E>,
): Coords | null {
  if (!entity || entity.lat == null || entity.lng == null) return null;
  const drawn = sources.isGlobe && sources.isPrimary ? sources.drawn() : null;
  if (drawn) return drawn;
  if (type === 'ship') return sources.interpShip(entity);
  if (type !== undefined && FLIGHT_TYPES.has(type)) return sources.interpFlight(entity);
  return [entity.lng, entity.lat];
}
