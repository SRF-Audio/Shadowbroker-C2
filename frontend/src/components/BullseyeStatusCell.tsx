'use client';

import React from 'react';
import { useBullseyeFormatter } from '@/hooks/useBullseyeFormatter';
import {
  BULLSEYE_COLORS,
  BULLSEYE_SLOT_LETTER,
  type BullseyeAnchor,
  type BullseyeSlot,
  type Bullseyes,
} from '@/lib/bullseye';

type Cursor = { lat: number; lng: number } | null;

function BullseyeLine({
  slot,
  anchor,
  cursor,
}: {
  slot: BullseyeSlot;
  anchor: BullseyeAnchor | null;
  cursor: Cursor;
}) {
  const format = useBullseyeFormatter(anchor);
  if (!anchor) return null;
  const readout = cursor ? format([cursor.lng, cursor.lat]) : null;
  return (
    <div
      data-testid={`bullseye-line-${slot}`}
      title={`${slot === 'primary' ? 'Primary' : 'Secondary'} bullseye: ${anchor.label}`}
      style={{ color: BULLSEYE_COLORS[slot] }}
    >
      <span className="hidden min-[1760px]:inline">BULLSEYE </span>
      {BULLSEYE_SLOT_LETTER[slot]} {readout ?? '—'}
    </div>
  );
}

export default function BullseyeStatusCell({
  bullseyes,
  cursor,
}: {
  bullseyes: Bullseyes;
  cursor: Cursor;
}) {
  if (!bullseyes.primary && !bullseyes.secondary) return null;
  return (
    <div
      data-testid="bullseye-cell"
      className="sb-chip flex h-[35px] w-[calc(17ch+1.25rem)] shrink-0 flex-col justify-center whitespace-nowrap px-2 font-mono text-[11px] font-bold leading-[14px] min-[1760px]:w-[calc(25ch+1.25rem)]"
    >
      <BullseyeLine slot="primary" anchor={bullseyes.primary} cursor={cursor} />
      <BullseyeLine slot="secondary" anchor={bullseyes.secondary} cursor={cursor} />
    </div>
  );
}
