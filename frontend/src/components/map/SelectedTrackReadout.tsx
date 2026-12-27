'use client';

import React from 'react';
import { Marker } from 'react-map-gl/maplibre';
import { formatSpeed, useUnitSystem } from '@/lib/unitSystem';
import { useVectorTip } from '@/lib/vectorTipPreference';
import {
  formatFlightLevel,
  formatHeading,
  formatVectorTip,
  type TrackReadout,
} from '@/lib/trackReadout';

export const SELECTION_OVERLAY_COLOR = '#a3e635';

export type VectorTip = {
  lng: number;
  lat: number;
  distanceNm: number;
  minutes: number;
};

type Props = {
  readout: TrackReadout | null;
  tip: VectorTip | null;
  side?: 'left' | 'right';
  dy?: number;
};

function SelectedTrackReadout({ readout, tip, side = 'right', dy = 0 }: Props) {
  const [unit] = useUnitSystem();
  const [tipEnabled, toggleTip] = useVectorTip();

  return (
    <>
      {readout && (
        <Marker
          key={side}
          longitude={readout.lng}
          latitude={readout.lat}
          anchor={side === 'right' ? 'left' : 'right'}
          offset={[side === 'right' ? 16 : -16, dy]}
          style={{ zIndex: 9 }}
        >
          <div
            data-testid="track-readout"
            data-side={side}
            className="pointer-events-none whitespace-nowrap rounded border px-1.5 py-1 font-mono text-[10px] leading-tight"
            style={{
              background: 'rgba(0, 0, 0, 0.2)',
              borderColor: 'rgba(163, 230, 53, 0.5)',
              color: SELECTION_OVERLAY_COLOR,
              textShadow: '0 0 3px #000, 0 0 3px #000',
            }}
          >
            <div>HDG {formatHeading(readout.heading)}</div>
            <div>SPD {formatSpeed(readout.speedKnots, unit)}</div>
            {readout.altitudeMeters !== null && (
              <div>ALT {formatFlightLevel(readout.altitudeMeters)}</div>
            )}
          </div>
        </Marker>
      )}
      {tip && (
        <Marker
          longitude={tip.lng}
          latitude={tip.lat}
          anchor="left"
          offset={[8, -10]}
          style={{ zIndex: 9 }}
        >
          <button
            type="button"
            data-testid="vector-tip"
            aria-pressed={tipEnabled}
            title={tipEnabled ? 'Hide vector label' : 'Show vector label'}
            onClick={(event) => {
              event.stopPropagation();
              toggleTip();
            }}
            className="whitespace-nowrap rounded font-mono text-[10px] leading-tight"
            style={{
              background: 'rgba(0, 0, 0, 0.2)',
              color: SELECTION_OVERLAY_COLOR,
              padding: tipEnabled ? '1px 4px' : '0 3px',
              opacity: tipEnabled ? 1 : 0.5,
              textShadow: '0 0 3px #000, 0 0 3px #000',
            }}
          >
            {tipEnabled ? formatVectorTip(tip.distanceNm, tip.minutes, unit) : '···'}
          </button>
        </Marker>
      )}
    </>
  );
}

export default React.memo(SelectedTrackReadout);
