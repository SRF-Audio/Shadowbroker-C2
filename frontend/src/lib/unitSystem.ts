import { useCallback, useSyncExternalStore } from 'react';

export type UnitSystem = 'nautical' | 'metric' | 'imperial';

export const UNIT_SYSTEM_STORAGE_KEY = 'sb_distance_unit';

export const DEFAULT_UNIT_SYSTEM: UnitSystem = 'nautical';

const UNIT_SYSTEM_ORDER: UnitSystem[] = ['nautical', 'metric', 'imperial'];

const LEGACY_VALUES: Record<string, UnitSystem> = { km: 'metric', mi: 'imperial' };

export const METERS_PER_NM = 1852;
export const METERS_PER_KM = 1000;
export const METERS_PER_MILE = 1609.344;
export const METERS_PER_FOOT = 0.3048;
export const KNOTS_TO_KMH = 1.852;
export const KNOTS_TO_MPH = 1.150779;

type UnitDefinition = {
  range: 'nm' | 'km' | 'mi';
  speed: 'kt' | 'km/h' | 'mph';
  metersPerRange: number;
  knotsToSpeed: number;
};

export const UNIT_DEFINITIONS: Record<UnitSystem, UnitDefinition> = {
  nautical: { range: 'nm', speed: 'kt', metersPerRange: METERS_PER_NM, knotsToSpeed: 1 },
  metric: { range: 'km', speed: 'km/h', metersPerRange: METERS_PER_KM, knotsToSpeed: KNOTS_TO_KMH },
  imperial: {
    range: 'mi',
    speed: 'mph',
    metersPerRange: METERS_PER_MILE,
    knotsToSpeed: KNOTS_TO_MPH,
  },
};

export const NEAR_ME_RADII: Record<UnitSystem, number[]> = {
  nautical: [50, 100, 250, 500],
  metric: [100, 250, 500, 1000],
  imperial: [50, 100, 500, 1000],
};

export function rangeUnit(system: UnitSystem): string {
  return UNIT_DEFINITIONS[system].range;
}

export function rangeToMeters(value: number, system: UnitSystem): number {
  return value * UNIT_DEFINITIONS[system].metersPerRange;
}

export function metersToRange(meters: number, system: UnitSystem): number {
  return meters / UNIT_DEFINITIONS[system].metersPerRange;
}

export function convertRange(value: number, from: UnitSystem, to: UnitSystem): number {
  return metersToRange(rangeToMeters(value, from), to);
}

export function unitToMiles(value: number, system: UnitSystem): number {
  return convertRange(value, system, 'imperial');
}

export function milesToUnit(miles: number, system: UnitSystem): number {
  return convertRange(miles, 'imperial', system);
}

export function formatRange(meters: number, system: UnitSystem, wholeFrom = 10): string {
  const { range, metersPerRange } = UNIT_DEFINITIONS[system];
  const value = meters / metersPerRange;
  if (value >= 1) return `${value.toFixed(value < wholeFrom ? 1 : 0)} ${range}`;
  if (system === 'imperial') return `${Math.round(meters / METERS_PER_FOOT)} ft`;
  return `${Math.round(meters)} m`;
}

export function formatSpeed(knots: number | null, system: UnitSystem): string {
  if (typeof knots !== 'number' || !Number.isFinite(knots) || knots < 0) return '---';
  const { speed, knotsToSpeed } = UNIT_DEFINITIONS[system];
  return `${Math.round(knots * knotsToSpeed)} ${speed}`;
}

export function parseUnitSystem(raw: string | null): UnitSystem {
  if (raw && raw in UNIT_DEFINITIONS) return raw as UnitSystem;
  return (raw && LEGACY_VALUES[raw]) || DEFAULT_UNIT_SYSTEM;
}

export function nextUnitSystem(system: UnitSystem): UnitSystem {
  return UNIT_SYSTEM_ORDER[(UNIT_SYSTEM_ORDER.indexOf(system) + 1) % UNIT_SYSTEM_ORDER.length];
}

let memorySystem: UnitSystem = DEFAULT_UNIT_SYSTEM;
const listeners = new Set<() => void>();

export function readUnitSystem(): UnitSystem {
  try {
    const raw = window.localStorage.getItem(UNIT_SYSTEM_STORAGE_KEY);
    if (raw !== null) return parseUnitSystem(raw);
  } catch {
    return memorySystem;
  }
  return memorySystem;
}

export function writeUnitSystem(system: UnitSystem): void {
  memorySystem = system;
  try {
    window.localStorage.setItem(UNIT_SYSTEM_STORAGE_KEY, system);
  } catch {
    return;
  } finally {
    listeners.forEach((listener) => listener());
  }
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  const onStorage = (event: StorageEvent) => {
    if (event.key === UNIT_SYSTEM_STORAGE_KEY) listener();
  };
  window.addEventListener('storage', onStorage);
  return () => {
    listeners.delete(listener);
    window.removeEventListener('storage', onStorage);
  };
}

export function useUnitSystem(): [UnitSystem, () => void] {
  const system = useSyncExternalStore(subscribe, readUnitSystem, () => DEFAULT_UNIT_SYSTEM);
  const cycle = useCallback(() => {
    writeUnitSystem(nextUnitSystem(readUnitSystem()));
  }, []);
  return [system, cycle];
}
