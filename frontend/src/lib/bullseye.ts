import { useCallback, useSyncExternalStore } from 'react';
import { relativeGeometry } from '@/lib/trackKinematics';
import { trueToMagnetic } from '@/lib/braaLine';
import { formatHeading } from '@/lib/trackReadout';
import type { BearingReference } from '@/lib/bearingReference';
import { formatRange, type UnitSystem } from '@/lib/unitSystem';

export const BULLSEYE_STORAGE_KEY = 'sb.bullseyes';

export const LEGACY_BULLSEYE_STORAGE_KEY = 'sb.bullseye';

export type BullseyeSlot = 'primary' | 'secondary';

export type Bullseyes = { primary: BullseyeAnchor | null; secondary: BullseyeAnchor | null };

export const NO_BULLSEYES: Bullseyes = { primary: null, secondary: null };

export const BULLSEYE_COLORS: Record<BullseyeSlot, string> = {
  primary: '#ff5252',
  secondary: '#60a5fa',
};

export const BULLSEYE_SLOT_LETTER: Record<BullseyeSlot, string> = { primary: 'P', secondary: 'S' };

export const BULLSEYE_PIN_LAYER_ID = 'ai-intel-pin-layer';

export type BullseyeKind = 'point' | 'pin' | 'track';

export type BullseyeAnchor = {
  kind: BullseyeKind;
  lng: number;
  lat: number;
  label: string;
};

export type BullseyeCandidate = {
  layerId?: string;
  properties?: Record<string, unknown> | null;
  coordinates?: [number, number] | null;
  speedKnots?: number | null;
};

function finite(value: unknown): value is number {
  return typeof value === 'number' && Number.isFinite(value);
}

function text(value: unknown): string {
  return value === undefined || value === null ? '' : String(value).trim();
}

export function resolveBullseyeAnchor(
  clicked: { lng: number; lat: number },
  candidate: BullseyeCandidate | null | undefined,
): BullseyeAnchor {
  const props = candidate?.properties ?? null;
  const coords = candidate?.coordinates ?? null;
  if (props && coords && !props.cluster) {
    if (candidate?.layerId === BULLSEYE_PIN_LAYER_ID) {
      const label = text(props.label) || text(props.id) || 'Pin';
      return { kind: 'pin', lng: coords[0], lat: coords[1], label };
    }
    const type = text(props.type);
    const id = text(props.id);
    const stationary = !finite(candidate?.speedKnots) || candidate.speedKnots === 0;
    if (type && id && stationary) {
      const label = text(props.name) || text(props.callsign) || `${type} ${id}`;
      return { kind: 'track', lng: coords[0], lat: coords[1], label };
    }
  }
  return { kind: 'point', lng: clicked.lng, lat: clicked.lat, label: '' };
}

export function bullseyeName(anchor: BullseyeAnchor): string {
  return anchor.kind === 'point' ? '' : anchor.label;
}

export function parseBullseye(raw: string | null): BullseyeAnchor | null {
  if (!raw) return null;
  try {
    const value = JSON.parse(raw) as Partial<BullseyeAnchor> | null;
    if (!value || typeof value !== 'object') return null;
    const { kind, lng, lat, label } = value;
    if (kind !== 'point' && kind !== 'pin' && kind !== 'track') return null;
    if (!finite(lng) || !finite(lat) || Math.abs(lat) > 90 || Math.abs(lng) > 180) return null;
    return { kind, lng, lat, label: typeof label === 'string' ? label : '' };
  } catch {
    return null;
  }
}

export function bullseyeBearingRange(
  anchor: BullseyeAnchor,
  target: [number, number],
  system: UnitSystem,
  reference: BearingReference = 'true',
  declinationDeg: number | null = null,
): string {
  const { bearingDeg, rangeM } = relativeGeometry(
    { lon: anchor.lng, lat: anchor.lat },
    { lon: target[0], lat: target[1] },
  );
  const useMagnetic = reference === 'magnetic' && declinationDeg !== null;
  const shown = useMagnetic ? trueToMagnetic(bearingDeg, declinationDeg) : bearingDeg;
  return `${formatHeading(shown)}${useMagnetic ? 'M' : 'T'} · ${formatRange(rangeM, system, 100)}`;
}

export function bullseyeReadout(
  anchor: BullseyeAnchor,
  target: [number, number],
  system: UnitSystem,
  reference: BearingReference = 'true',
  declinationDeg: number | null = null,
): string {
  return `BULLS ${bullseyeBearingRange(anchor, target, system, reference, declinationDeg)}`;
}

export function parseBullseyes(raw: string | null, legacyRaw: string | null = null): Bullseyes {
  if (raw) {
    try {
      const value = JSON.parse(raw) as Partial<Record<BullseyeSlot, unknown>> | null;
      if (value && typeof value === 'object') {
        return {
          primary: parseBullseye(JSON.stringify(value.primary ?? null)),
          secondary: parseBullseye(JSON.stringify(value.secondary ?? null)),
        };
      }
    } catch {
      return NO_BULLSEYES;
    }
    return NO_BULLSEYES;
  }
  const legacy = parseBullseye(legacyRaw);
  return legacy ? { primary: legacy, secondary: null } : NO_BULLSEYES;
}

const listeners = new Set<() => void>();
let cachedKey: string | undefined;
let cachedValue: Bullseyes = NO_BULLSEYES;

export function readBullseyes(): Bullseyes {
  let raw: string | null = null;
  let legacyRaw: string | null = null;
  try {
    raw = window.localStorage.getItem(BULLSEYE_STORAGE_KEY);
    legacyRaw = window.localStorage.getItem(LEGACY_BULLSEYE_STORAGE_KEY);
  } catch {
    return NO_BULLSEYES;
  }
  const key = `${raw}|${legacyRaw}`;
  if (key !== cachedKey) {
    cachedKey = key;
    cachedValue = parseBullseyes(raw, legacyRaw);
  }
  return cachedValue;
}

export function clearBullseyes(): void {
  try {
    window.localStorage.setItem(BULLSEYE_STORAGE_KEY, JSON.stringify(NO_BULLSEYES));
    window.localStorage.removeItem(LEGACY_BULLSEYE_STORAGE_KEY);
  } catch {
    return;
  } finally {
    listeners.forEach((listener) => listener());
  }
}

export function writeBullseye(slot: BullseyeSlot, anchor: BullseyeAnchor | null): void {
  const next = { ...readBullseyes(), [slot]: anchor };
  try {
    window.localStorage.setItem(BULLSEYE_STORAGE_KEY, JSON.stringify(next));
    window.localStorage.removeItem(LEGACY_BULLSEYE_STORAGE_KEY);
  } catch {
    return;
  } finally {
    listeners.forEach((listener) => listener());
  }
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  const onStorage = (event: StorageEvent) => {
    if (event.key === BULLSEYE_STORAGE_KEY || event.key === LEGACY_BULLSEYE_STORAGE_KEY) listener();
  };
  window.addEventListener('storage', onStorage);
  return () => {
    listeners.delete(listener);
    window.removeEventListener('storage', onStorage);
  };
}

export function useBullseyes(): [Bullseyes, (slot: BullseyeSlot, anchor: BullseyeAnchor | null) => void] {
  const bullseyes = useSyncExternalStore(subscribe, readBullseyes, () => NO_BULLSEYES);
  const set = useCallback((slot: BullseyeSlot, anchor: BullseyeAnchor | null) => writeBullseye(slot, anchor), []);
  return [bullseyes, set];
}
