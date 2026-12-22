'use client';

import { useEffect, useState } from 'react';
import { API_BASE } from '@/lib/api';

export type AircraftPhoto = {
  imageUrl: string;
  pageUrl: string;
  photographer: string;
};

export type AircraftPhotoState = { photo: AircraftPhoto | null; loading: boolean };

const cache = new Map<string, AircraftPhoto | null>();
const inflight = new Map<string, Promise<AircraftPhoto | null>>();

function loadAircraftPhoto(icao24: string): Promise<AircraftPhoto | null> {
  if (cache.has(icao24)) return Promise.resolve(cache.get(icao24) ?? null);
  const running = inflight.get(icao24);
  if (running) return running;
  const request = fetch(`${API_BASE}/api/aircraft-photos/${encodeURIComponent(icao24)}`)
    .then(async (res) => {
      if (res.status === 404) {
        cache.set(icao24, null);
        return null;
      }
      if (!res.ok) return null;
      const body = (await res.json()) as { image_url?: string; page_url?: string; photographer?: string };
      if (!body.image_url || !body.page_url) return null;
      const photo: AircraftPhoto = {
        imageUrl: body.image_url,
        pageUrl: body.page_url,
        photographer: body.photographer || '',
      };
      cache.set(icao24, photo);
      return photo;
    })
    .catch(() => null)
    .finally(() => {
      inflight.delete(icao24);
    });
  inflight.set(icao24, request);
  return request;
}

export function useAircraftPhoto(icao24: string | undefined): AircraftPhotoState {
  const [settled, setSettled] = useState<{ key: string; photo: AircraftPhoto | null } | null>(null);
  useEffect(() => {
    if (!icao24) return;
    let live = true;
    void loadAircraftPhoto(icao24).then((photo) => {
      if (live) setSettled({ key: icao24, photo });
    });
    return () => {
      live = false;
    };
  }, [icao24]);
  if (!icao24) return { photo: null, loading: false };
  if (settled?.key !== icao24) return { photo: null, loading: true };
  return { photo: settled.photo, loading: false };
}
