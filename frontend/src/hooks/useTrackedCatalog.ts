'use client';

import { useEffect, useState } from 'react';
import { API_BASE } from '@/lib/api';

export type TrackedCatalog = {
  categories: string[];
  operators: string[];
  source: { name: string; url: string; license: string; license_url: string } | null;
};

const EMPTY_CATALOG: TrackedCatalog = { categories: [], operators: [], source: null };

let pending: Promise<TrackedCatalog> | null = null;

function loadTrackedCatalog(): Promise<TrackedCatalog> {
  if (!pending) {
    pending = fetch(`${API_BASE}/api/tracked/catalog`)
      .then((res) => {
        if (!res.ok) throw new Error(`catalog ${res.status}`);
        return res.json();
      })
      .then((body): TrackedCatalog => ({
        categories: Array.isArray(body?.categories) ? body.categories : [],
        operators: Array.isArray(body?.operators) ? body.operators : [],
        source: body?.source ?? null,
      }))
      .catch(() => {
        pending = null;
        return EMPTY_CATALOG;
      });
  }
  return pending;
}

export function useTrackedCatalog(): TrackedCatalog {
  const [catalog, setCatalog] = useState<TrackedCatalog>(EMPTY_CATALOG);
  useEffect(() => {
    let live = true;
    void loadTrackedCatalog().then((value) => {
      if (live) setCatalog(value);
    });
    return () => {
      live = false;
    };
  }, []);
  return catalog;
}
