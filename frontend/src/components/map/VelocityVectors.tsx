'use client';

import React, { useMemo } from 'react';
import { Layer, Source } from 'react-map-gl/maplibre';
import type { VelocityVector } from '@/lib/velocityVector';

type Props = {
  primary: VelocityVector | null;
  secondary: VelocityVector | null;
  primaryColor: string;
  secondaryColor: string;
};

function lineData(vector: VelocityVector) {
  return {
    type: 'Feature',
    properties: {},
    geometry: { type: 'LineString', coordinates: vector.coordinates },
  } as const;
}

function tipData(vector: VelocityVector) {
  return {
    type: 'Feature',
    properties: {},
    geometry: { type: 'Point', coordinates: vector.tip },
  } as const;
}

function VectorLayers({
  id,
  vector,
  color,
}: {
  id: string;
  vector: VelocityVector | null;
  color: string;
}) {
  const line = useMemo(() => (vector ? lineData(vector) : null), [vector]);
  const tip = useMemo(() => (vector ? tipData(vector) : null), [vector]);
  if (!line || !tip) return null;
  return (
    <>
      <Source id={`${id}-line`} type="geojson" data={line}>
        <Layer
          id={`${id}-line-glow`}
          type="line"
          layout={{ 'line-cap': 'round' }}
          paint={{ 'line-color': color, 'line-width': 9, 'line-blur': 6, 'line-opacity': 0.4 }}
        />
        <Layer
          id={`${id}-line-layer`}
          type="line"
          layout={{ 'line-cap': 'round' }}
          paint={{ 'line-color': color, 'line-width': 1.1, 'line-opacity': 0.75 }}
        />
      </Source>
      <Source id={`${id}-tip`} type="geojson" data={tip}>
        <Layer
          id={`${id}-tip-layer`}
          type="circle"
          paint={{
            'circle-radius': 4,
            'circle-color': 'transparent',
            'circle-stroke-width': 1.2,
            'circle-stroke-color': color,
            'circle-stroke-opacity': 0.8,
          }}
        />
      </Source>
    </>
  );
}

function VelocityVectors({ primary, secondary, primaryColor, secondaryColor }: Props) {
  return (
    <>
      <VectorLayers id="velocity-primary" vector={primary} color={primaryColor} />
      <VectorLayers id="velocity-secondary" vector={secondary} color={secondaryColor} />
    </>
  );
}

export default React.memo(VelocityVectors);
