'use client';

import { useEffect, useState } from 'react';
import { API_BASE } from '@/lib/api';

export type FilterEmphasisConfig = {
  fit: {
    enabled: boolean;
    margin_px: number;
    min_zoom: number;
    max_zoom: number;
    duration_ms: number;
  };
  highlight: {
    enabled: boolean;
    color: string;
    width_px: number;
    radius_px: number;
    opacity: number;
  };
};

let cached: FilterEmphasisConfig | null = null;
let inflight: Promise<FilterEmphasisConfig | null> | null = null;

async function requestConfig(): Promise<FilterEmphasisConfig | null> {
  try {
    const res = await fetch(`${API_BASE}/api/filter-emphasis-config`, { cache: 'no-store' });
    if (!res.ok) return null;
    cached = (await res.json()) as FilterEmphasisConfig;
    return cached;
  } catch {
    return null;
  } finally {
    inflight = null;
  }
}

export function __resetFilterEmphasisConfigCache(): void {
  cached = null;
  inflight = null;
}

export function useFilterEmphasisConfig(): FilterEmphasisConfig | null {
  const [config, setConfig] = useState<FilterEmphasisConfig | null>(cached);

  useEffect(() => {
    if (cached) {
      setConfig(cached);
      return;
    }
    let cancelled = false;
    if (!inflight) inflight = requestConfig();
    void inflight.then((resolved) => {
      if (!cancelled && resolved) setConfig(resolved);
    });
    return () => {
      cancelled = true;
    };
  }, []);

  return config;
}
