import { useCallback, useSyncExternalStore } from 'react';
import { relativeGeometry } from '@/lib/trackKinematics';
import { trueToMagnetic } from '@/lib/braaLine';
import { formatHeading } from '@/lib/trackReadout';
import type { BearingReference } from '@/lib/bearingReference';
import { formatRange, type UnitSystem } from '@/lib/unitSystem';

export const BULLSEYE_STORAGE_KEY = 'sb.bullseye';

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
  return { kind: 'point', lng: clicked.lng, lat: clicked.lat, label: 'Point' };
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

export function bullseyeReadout(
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
  return `BULLS ${formatHeading(shown)}${useMagnetic ? 'M' : 'T'} · ${formatRange(rangeM, system, 100)}`;
}

const listeners = new Set<() => void>();
let cachedRaw: string | null | undefined;
let cachedValue: BullseyeAnchor | null = null;

export function readBullseye(): BullseyeAnchor | null {
  let raw: string | null = null;
  try {
    raw = window.localStorage.getItem(BULLSEYE_STORAGE_KEY);
  } catch {
    return null;
  }
  if (raw !== cachedRaw) {
    cachedRaw = raw;
    cachedValue = parseBullseye(raw);
  }
  return cachedValue;
}

export function writeBullseye(anchor: BullseyeAnchor | null): void {
  try {
    if (anchor) window.localStorage.setItem(BULLSEYE_STORAGE_KEY, JSON.stringify(anchor));
    else window.localStorage.removeItem(BULLSEYE_STORAGE_KEY);
  } catch {
    return;
  } finally {
    listeners.forEach((listener) => listener());
  }
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  const onStorage = (event: StorageEvent) => {
    if (event.key === BULLSEYE_STORAGE_KEY) listener();
  };
  window.addEventListener('storage', onStorage);
  return () => {
    listeners.delete(listener);
    window.removeEventListener('storage', onStorage);
  };
}

export function useBullseye(): [BullseyeAnchor | null, (anchor: BullseyeAnchor | null) => void] {
  const anchor = useSyncExternalStore(subscribe, readBullseye, () => null);
  const set = useCallback((next: BullseyeAnchor | null) => writeBullseye(next), []);
  return [anchor, set];
}
