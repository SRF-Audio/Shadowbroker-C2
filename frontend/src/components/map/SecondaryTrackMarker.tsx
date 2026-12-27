'use client';

import React from 'react';
import { Marker } from 'react-map-gl/maplibre';

export const SECONDARY_OVERLAY_COLOR = '#f0abfc';

type Props = {
  position: [number, number] | null;
  label: string;
  labelSide?: 'left' | 'right';
};

function SecondaryTrackMarker({ position, label, labelSide = 'right' }: Props) {
  return (
    <>
      {position && (
        <Marker longitude={position[0]} latitude={position[1]} anchor="center" style={{ zIndex: 8 }}>
          <div
            data-testid="secondary-track-ring"
            className="pointer-events-none relative h-7 w-7 rounded-full border-2 border-dashed"
            style={{ borderColor: SECONDARY_OVERLAY_COLOR, boxShadow: '0 0 6px #000' }}
          >
            <span
              className={`absolute top-1/2 -translate-y-1/2 whitespace-nowrap font-mono text-[10px] ${
                labelSide === 'right' ? 'left-full ml-1' : 'right-full mr-1'
              }`}
              style={{ color: SECONDARY_OVERLAY_COLOR, textShadow: '0 0 3px #000, 0 0 3px #000' }}
            >
              {label}
            </span>
          </div>
        </Marker>
      )}
    </>
  );
}

export default React.memo(SecondaryTrackMarker);
