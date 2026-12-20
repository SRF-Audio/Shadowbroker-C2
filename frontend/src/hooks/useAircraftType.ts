'use client';

import { useEffect, useState } from 'react';
import { API_BASE } from '@/lib/api';

export type AircraftType = {
  typeCode: string;
  typeName: string;
  wikiTitle: string | null;
};

const NO_TYPE: AircraftType = { typeCode: '', typeName: '', wikiTitle: null };

const cache = new Map<string, AircraftType>();
const inflight = new Map<string, Promise<AircraftType>>();

function loadAircraftType(typeCode: string): Promise<AircraftType> {
  const cached = cache.get(typeCode);
  if (cached) return Promise.resolve(cached);
  const running = inflight.get(typeCode);
  if (running) return running;
  const request = fetch(`${API_BASE}/api/aircraft-types/${encodeURIComponent(typeCode)}`)
    .then(async (res) => {
      if (!res.ok) return NO_TYPE;
      const body = (await res.json()) as { type_code?: string; type_name?: string; wiki_title?: string | null };
      const resolved: AircraftType = {
        typeCode: body.type_code || typeCode,
        typeName: body.type_name || '',
        wikiTitle: body.wiki_title || null,
      };
      cache.set(typeCode, resolved);
      return resolved;
    })
    .catch(() => NO_TYPE)
    .finally(() => {
      inflight.delete(typeCode);
    });
  inflight.set(typeCode, request);
  return request;
}

export function useAircraftType(typeCode: string | undefined): AircraftType {
  const [resolved, setResolved] = useState<{ code: string; value: AircraftType } | null>(null);
  useEffect(() => {
    if (!typeCode) return;
    let live = true;
    void loadAircraftType(typeCode).then((value) => {
      if (live) setResolved({ code: typeCode, value });
    });
    return () => {
      live = false;
    };
  }, [typeCode]);
  return typeCode && resolved?.code === typeCode ? resolved.value : NO_TYPE;
}
