'use client';

import { useEffect, useState } from 'react';
import { API_BASE } from '@/lib/api';

export type DeclinationState = { declinationDeg: number | null; loading: boolean };

const cache = new Map<string, number | null>();
const inflight = new Map<string, Promise<number | null>>();

function cellKey(lat: number, lng: number): string {
  return `${Math.round(lat)},${Math.round(lng)}`;
}

function loadDeclination(lat: number, lng: number): Promise<number | null> {
  const key = cellKey(lat, lng);
  if (cache.has(key)) return Promise.resolve(cache.get(key) ?? null);
  const running = inflight.get(key);
  if (running) return running;
  const [cellLat, cellLng] = key.split(',').map(Number);
  const request = fetch(`${API_BASE}/api/magnetic-declination?lat=${cellLat}&lng=${cellLng}`)
    .then(async (res) => {
      if (!res.ok) return null;
      const body = (await res.json()) as { available?: boolean; declination_deg?: number };
      if (!body.available || typeof body.declination_deg !== 'number') {
        if (body.available === false) cache.set(key, null);
        return null;
      }
      cache.set(key, body.declination_deg);
      return body.declination_deg;
    })
    .catch(() => null)
    .finally(() => {
      inflight.delete(key);
    });
  inflight.set(key, request);
  return request;
}

export function clearDeclinationCacheForTests(): void {
  cache.clear();
  inflight.clear();
}

export function useMagneticDeclination(
  position: [number, number] | null,
  enabled: boolean,
): DeclinationState {
  const lng = position ? position[0] : null;
  const lat = position ? position[1] : null;
  const key = enabled && lat !== null && lng !== null ? cellKey(lat, lng) : null;
  const [settled, setSettled] = useState<{ key: string; value: number | null } | null>(null);
  useEffect(() => {
    if (key === null || lat === null || lng === null) return;
    let live = true;
    loadDeclination(lat, lng).then((value) => {
      if (live) setSettled({ key, value });
    });
    return () => {
      live = false;
    };
  }, [key, lat, lng]);
  if (key === null) return { declinationDeg: null, loading: false };
  if (settled?.key !== key) return { declinationDeg: null, loading: true };
  return { declinationDeg: settled.value, loading: false };
}
