'use client';

import React, { useMemo } from 'react';
import { Layer, Marker, Source } from 'react-map-gl/maplibre';
import { buildBraaLine } from '@/lib/braaLine';
import { useUnitSystem } from '@/lib/unitSystem';

export const BRAA_LINE_COLOR = '#f5f5f5';

type Props = {
  primary: [number, number] | null;
  secondary: [number, number] | null;
};

function BraaLine({ primary, secondary }: Props) {
  const [unit] = useUnitSystem();
  const braa = useMemo(() => buildBraaLine(primary, secondary, unit), [primary, secondary, unit]);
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
          id="braa-line-layer"
          type="line"
          paint={{ 'line-color': BRAA_LINE_COLOR, 'line-width': 1.5, 'line-opacity': 0.85 }}
        />
      </Source>
      <Marker longitude={braa.midpoint[0]} latitude={braa.midpoint[1]} anchor="center" style={{ zIndex: 9 }}>
        <div
          data-testid="braa-label"
          className="pointer-events-none whitespace-nowrap rounded px-1 font-mono text-[10px] leading-tight"
          style={{
            background: 'rgba(0, 0, 0, 0.45)',
            color: BRAA_LINE_COLOR,
            textShadow: '0 0 3px #000, 0 0 3px #000',
          }}
        >
          {braa.label}
        </div>
      </Marker>
    </>
  );
}

export default React.memo(BraaLine);
