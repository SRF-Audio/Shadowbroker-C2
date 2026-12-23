'use client';

import React from 'react';
import { Marker } from 'react-map-gl/maplibre';

export const SECONDARY_OVERLAY_COLOR = '#f0abfc';

type Props = {
  position: [number, number] | null;
  label: string;
  canSwap: boolean;
  onSwap?: () => void;
};

function SecondaryTrackMarker({ position, label, canSwap, onSwap }: Props) {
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
              className="absolute left-full top-1/2 ml-1 -translate-y-1/2 whitespace-nowrap font-mono text-[10px]"
              style={{ color: SECONDARY_OVERLAY_COLOR, textShadow: '0 0 3px #000, 0 0 3px #000' }}
            >
              {label}
            </span>
          </div>
        </Marker>
      )}
      {canSwap && (
        <button
          type="button"
          data-testid="swap-selection"
          onClick={onSwap}
          title="Swap primary and secondary (X)"
          className="absolute bottom-24 left-1/2 z-10 -translate-x-1/2 rounded border px-2 py-1 font-mono text-[10px] uppercase tracking-wider"
          style={{
            background: 'rgba(0, 0, 0, 0.6)',
            borderColor: SECONDARY_OVERLAY_COLOR,
            color: SECONDARY_OVERLAY_COLOR,
          }}
        >
          Swap 1 / 2
        </button>
      )}
    </>
  );
}

export default React.memo(SecondaryTrackMarker);
