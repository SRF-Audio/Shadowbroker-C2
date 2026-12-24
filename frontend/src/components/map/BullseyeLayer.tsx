'use client';

import React from 'react';
import { Marker } from 'react-map-gl/maplibre';
import { bullseyeReadout, type BullseyeAnchor } from '@/lib/bullseye';
import { useMagneticDeclination } from '@/hooks/useMagneticDeclination';
import { useBearingReference } from '@/lib/bearingReference';
import { useUnitSystem } from '@/lib/unitSystem';

export const BULLSEYE_COLOR = '#fbbf24';

export function useBullseyeFormatter(anchor: BullseyeAnchor | null) {
  const [unit] = useUnitSystem();
  const [reference] = useBearingReference();
  const { declinationDeg } = useMagneticDeclination(
    anchor ? [anchor.lng, anchor.lat] : null,
    reference === 'magnetic',
  );
  return React.useCallback(
    (target: [number, number]) =>
      anchor ? bullseyeReadout(anchor, target, unit, reference, declinationDeg) : null,
    [anchor, unit, reference, declinationDeg],
  );
}

type Props = {
  anchor: BullseyeAnchor | null;
  format: (target: [number, number]) => string | null;
  primary: [number, number] | null;
  secondary: [number, number] | null;
  onClear: () => void;
};

function BullseyeLayer({ anchor, format, primary, secondary, onClear }: Props) {
  if (!anchor) return null;
  const rows = [
    { key: 'primary', name: 'PRI', text: primary ? format(primary) : null },
    { key: 'secondary', name: 'SEC', text: secondary ? format(secondary) : null },
  ].filter((row) => row.text);
  return (
    <>
      <Marker longitude={anchor.lng} latitude={anchor.lat} anchor="center" style={{ zIndex: 8 }}>
        <svg
          data-testid="bullseye-marker"
          width="26"
          height="26"
          viewBox="0 0 26 26"
          className="pointer-events-none"
          fill="none"
          stroke={BULLSEYE_COLOR}
          strokeWidth="1.5"
        >
          <circle cx="13" cy="13" r="11" />
          <circle cx="13" cy="13" r="6" />
          <circle cx="13" cy="13" r="1.5" fill={BULLSEYE_COLOR} />
        </svg>
      </Marker>
      <div
        data-testid="bullseye-readout"
        className="absolute bottom-24 left-4 z-20 rounded border px-2 py-1 font-mono text-[10px] leading-tight"
        style={{
          background: 'rgba(0, 0, 0, 0.55)',
          borderColor: 'rgba(251, 191, 36, 0.5)',
          color: BULLSEYE_COLOR,
        }}
      >
        <div className="flex items-center gap-2">
          <span>BULLSEYE {anchor.label}</span>
          <button
            type="button"
            data-testid="bullseye-clear"
            title="Clear bullseye"
            onClick={onClear}
            className="opacity-70 hover:opacity-100"
          >
            ✕
          </button>
        </div>
        {rows.map((row) => (
          <div key={row.key}>
            {row.name} {row.text}
          </div>
        ))}
      </div>
    </>
  );
}

export default React.memo(BullseyeLayer);
