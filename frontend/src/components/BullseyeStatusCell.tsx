'use client';

import React from 'react';
import { useBullseyeFormatter } from '@/hooks/useBullseyeFormatter';
import {
  BULLSEYE_COLORS,
  BULLSEYE_SLOT_LETTER,
  type BullseyeAnchor,
  type BullseyeSlot,
} from '@/lib/bullseye';

type Props = {
  slot: BullseyeSlot;
  anchor: BullseyeAnchor | null;
  cursor: { lat: number; lng: number } | null;
};

export default function BullseyeStatusCell({ slot, anchor, cursor }: Props) {
  const format = useBullseyeFormatter(anchor);
  if (!anchor) return null;
  const readout = cursor ? format([cursor.lng, cursor.lat]) : null;
  const color = BULLSEYE_COLORS[slot];
  return (
    <div
        data-testid={`bullseye-cell-${slot}`}
        className="flex flex-col items-center min-w-[150px] max-w-[190px]"
      >
        <div className="max-w-full truncate text-[11px] font-mono tracking-[0.14em]" style={{ color }}>
          BULLSEYE {BULLSEYE_SLOT_LETTER[slot]} · {anchor.label}
        </div>
        <div className="text-[14px] font-mono font-bold tracking-wide whitespace-nowrap" style={{ color }}>
          {readout ?? '—'}
        </div>
    </div>
  );
}
