'use client';

import React, { useEffect, useState } from 'react';
import dynamic from 'next/dynamic';
import type { Map as MapLibreMap } from 'maplibre-gl';
import ErrorBoundary from '@/components/ErrorBoundary';
import { santaSeason } from './santaCalendar';

const SantaLayer = dynamic(
  () =>
    import('./SantaLayer').catch((error) => {
      console.warn('Santa could not be loaded', error);
      return { default: () => null };
    }),
  { ssr: false },
);

export function SantaSeason({ map, clicksPassThrough }: { map: MapLibreMap | null; clicksPassThrough: boolean }) {
  const [year, setYear] = useState<number | null>(null);
  useEffect(() => {
    const check = () => setYear(santaSeason(Date.now())?.year ?? null);
    check();
    const timer = window.setInterval(check, 60_000);
    return () => window.clearInterval(timer);
  }, []);
  if (!map || !year) return null;
  return (
    <ErrorBoundary key={year} name="Santa" fallback={<></>}>
      <SantaLayer map={map} clicksPassThrough={clicksPassThrough} />
    </ErrorBoundary>
  );
}
