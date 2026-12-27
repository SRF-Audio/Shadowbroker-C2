'use client';

import React, { useMemo } from 'react';
import { Layer, Marker, Source } from 'react-map-gl/maplibre';
import { buildBraaLine, type BraaMotion } from '@/lib/braaLine';
import { useMagneticDeclination } from '@/hooks/useMagneticDeclination';
import { useBearingReference } from '@/lib/bearingReference';
import { useUnitSystem } from '@/lib/unitSystem';

export const BRAA_LINE_COLOR = '#f5f5f5';

type Props = {
  primary: [number, number] | null;
  secondary: [number, number] | null;
  primaryMotion?: BraaMotion | null;
  secondaryMotion?: BraaMotion | null;
};

function BraaLine({ primary, secondary, primaryMotion = null, secondaryMotion = null }: Props) {
  const [unit] = useUnitSystem();
  const [reference, toggleReference] = useBearingReference();
  const { declinationDeg, loading } = useMagneticDeclination(
    primary && secondary ? primary : null,
    reference === 'magnetic',
  );
  const braa = useMemo(
    () =>
      buildBraaLine(primary, secondary, unit, reference, declinationDeg, {
        primary: primaryMotion,
        secondary: secondaryMotion,
      }),
    [primary, secondary, unit, reference, declinationDeg, primaryMotion, secondaryMotion],
  );
  const unavailable = reference === 'magnetic' && !loading && declinationDeg === null;
  let title = 'Showing true bearing. Click for magnetic.';
  if (reference === 'magnetic') {
    title = unavailable
      ? 'Magnetic bearing unavailable, showing true. Click for true.'
      : 'Showing magnetic bearing. Click for true.';
  }
  const data = useMemo(
    () =>
      braa
        ? ({
            type: 'Feature',
            properties: {},
            geometry: { type: 'LineString', coordinates: braa.coordinates },
          } as const)
        : null,
    [braa],
  );
  if (!braa || !data) return null;
  return (
    <>
      <Source id="braa-line" type="geojson" data={data}>
        <Layer
          id="braa-line-glow"
          type="line"
          layout={{ 'line-cap': 'round' }}
          paint={{ 'line-color': BRAA_LINE_COLOR, 'line-width': 8, 'line-blur': 6, 'line-opacity': 0.38 }}
        />
        <Layer
          id="braa-line-layer"
          type="line"
          layout={{ 'line-cap': 'round' }}
          paint={{ 'line-color': BRAA_LINE_COLOR, 'line-width': 0.9, 'line-opacity': 0.7 }}
        />
      </Source>
      <Marker longitude={braa.midpoint[0]} latitude={braa.midpoint[1]} anchor="center" style={{ zIndex: 9 }}>
        <button
          type="button"
          data-testid="braa-label"
          aria-pressed={reference === 'magnetic'}
          title={title}
          onClick={(event) => {
            event.stopPropagation();
            toggleReference();
          }}
          className="whitespace-nowrap rounded px-1 font-mono text-[10px] leading-tight"
          style={{
            background: 'rgba(0, 0, 0, 0.45)',
            color: BRAA_LINE_COLOR,
            opacity: unavailable ? 0.6 : 1,
            textShadow: '0 0 3px #000, 0 0 3px #000',
          }}
        >
          {braa.label}
        </button>
      </Marker>
    </>
  );
}

export default React.memo(BraaLine);
