'use client';

import React from 'react';
import { Marker } from 'react-map-gl/maplibre';
import {
  BULLSEYE_COLORS,
  BULLSEYE_SLOT_LETTER,
  type BullseyeAnchor,
  type BullseyeSlot,
  type Bullseyes,
} from '@/lib/bullseye';

export type BullseyeFormatter = (target: [number, number]) => string | null;

type Props = {
  bullseyes: Bullseyes;
  formatPrimary: BullseyeFormatter;
  formatSecondary: BullseyeFormatter;
  primary: [number, number] | null;
  secondary: [number, number] | null;
  onClear: (slot: BullseyeSlot) => void;
};

const SLOTS: BullseyeSlot[] = ['primary', 'secondary'];

function Ring({ slot, anchor }: { slot: BullseyeSlot; anchor: BullseyeAnchor }) {
  const color = BULLSEYE_COLORS[slot];
  return (
    <Marker longitude={anchor.lng} latitude={anchor.lat} anchor="center" style={{ zIndex: 8 }}>
      <div data-testid={`bullseye-marker-${slot}`} className="pointer-events-none relative">
        <svg width="26" height="26" viewBox="0 0 26 26" fill="none" stroke={color} strokeWidth="2">
          <circle cx="13" cy="13" r="11" />
          <circle cx="13" cy="13" r="6" />
          <circle cx="13" cy="13" r="1.5" fill={color} />
        </svg>
        <span
          className="absolute left-full top-0 ml-0.5 font-mono text-[10px] font-bold leading-none"
          style={{ color, textShadow: '0 0 3px #000, 0 0 3px #000' }}
        >
          {BULLSEYE_SLOT_LETTER[slot]}
        </span>
      </div>
    </Marker>
  );
}

function BullseyeLayer({
  bullseyes,
  formatPrimary,
  formatSecondary,
  primary,
  secondary,
  onClear,
}: Props) {
  const formats: Record<BullseyeSlot, BullseyeFormatter> = {
    primary: formatPrimary,
    secondary: formatSecondary,
  };
  const hasSelection = Boolean(primary || secondary);
  return (
    <>
      {SLOTS.map((slot) => {
        const anchor = bullseyes[slot];
        return anchor ? <Ring key={slot} slot={slot} anchor={anchor} /> : null;
      })}
      {hasSelection && (
        <div
          data-testid="bullseye-readout"
          className="sb-bullseye-readout absolute z-20 flex flex-col gap-1 rounded border px-2 py-1 font-mono text-[10px] leading-tight"
          style={{ background: 'rgba(0, 0, 0, 0.55)', borderColor: 'rgba(255, 255, 255, 0.25)' }}
        >
          {SLOTS.map((slot) => {
            const anchor = bullseyes[slot];
            if (!anchor) return null;
            const rows = [
              { key: 'primary', name: 'PRI', text: primary ? formats[slot](primary) : null },
              { key: 'secondary', name: 'SEC', text: secondary ? formats[slot](secondary) : null },
            ].filter((row) => row.text);
            return (
              <div key={slot} data-testid={`bullseye-readout-${slot}`} style={{ color: BULLSEYE_COLORS[slot] }}>
                <div className="flex items-center gap-2">
                  <span>
                    BULLSEYE {BULLSEYE_SLOT_LETTER[slot]} {anchor.label}
                  </span>
                  <button
                    type="button"
                    data-testid={`bullseye-clear-${slot}`}
                    title={`Clear ${slot} bullseye`}
                    onClick={() => onClear(slot)}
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
            );
          })}
        </div>
      )}
    </>
  );
}

export default React.memo(BullseyeLayer);
