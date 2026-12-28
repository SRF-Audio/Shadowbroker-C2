'use client';

import React, { useCallback, useState } from 'react';
import MapContextMenu from '@/components/map/MapContextMenu';
import { useBullseyeFormatter } from '@/hooks/useBullseyeFormatter';
import {
  BULLSEYE_COLORS,
  BULLSEYE_SLOT_LETTER,
  bullseyeName,
  clearBullseyes,
  writeBullseye,
  type BullseyeSlot,
  type Bullseyes,
} from '@/lib/bullseye';

type Cursor = { lat: number; lng: number } | null;

const SLOTS: BullseyeSlot[] = ['primary', 'secondary'];

function slotTitle(slot: BullseyeSlot, name: string): string {
  const base = `${slot === 'primary' ? 'Primary' : 'Secondary'} bullseye`;
  return name ? `${base}: ${name}` : base;
}

export default function BullseyeStatusCell({
  bullseyes,
  cursor,
  compact = false,
}: {
  bullseyes: Bullseyes;
  cursor: Cursor;
  compact?: boolean;
}) {
  const formats = {
    primary: useBullseyeFormatter(bullseyes.primary),
    secondary: useBullseyeFormatter(bullseyes.secondary),
  };
  const lines = SLOTS.flatMap((slot) => {
    const anchor = bullseyes[slot];
    if (!anchor) return [];
    const readout = cursor ? formats[slot]([cursor.lng, cursor.lat]) : null;
    return [
      {
        slot,
        title: slotTitle(slot, bullseyeName(anchor)),
        text: `${BULLSEYE_SLOT_LETTER[slot]} ${readout ?? '—'}`,
      },
    ];
  });
  const [menu, setMenu] = useState<{ x: number; y: number; slot: BullseyeSlot } | null>(null);
  const closeMenu = useCallback(() => setMenu(null), []);
  const openMenu = (slot: BullseyeSlot) => (event: React.MouseEvent) => {
    event.preventDefault();
    setMenu({ x: event.clientX, y: event.clientY, slot });
  };
  if (lines.length === 0) return null;
  const both = Boolean(bullseyes.primary && bullseyes.secondary);
  return (
    <>
      <div
        data-testid="bullseye-cell"
        className={`sb-chip flex h-[35px] w-[calc(17ch+1.25rem)] shrink-0 flex-col justify-center whitespace-nowrap px-2 font-mono text-[11px] font-bold leading-[13px] ${compact ? '' : 'min-[1760px]:hidden'}`}
      >
        {lines.map((line) => (
          <div
            key={line.slot}
            data-testid={`bullseye-line-${line.slot}`}
            title={line.title}
            onContextMenu={openMenu(line.slot)}
            style={{ color: BULLSEYE_COLORS[line.slot] }}
          >
            {line.text}
          </div>
        ))}
      </div>
      {lines.map((line) => (
        <div
          key={line.slot}
          data-testid={`bullseye-chip-${line.slot}`}
          title={line.title}
          onContextMenu={openMenu(line.slot)}
          className={`sb-chip hidden h-[35px] w-[calc(25ch+2rem)] shrink-0 items-center justify-center whitespace-nowrap px-4 font-mono text-[11px] font-bold ${compact ? '' : 'min-[1760px]:flex'}`}
          style={{ color: BULLSEYE_COLORS[line.slot] }}
        >
          BULLSEYE {line.text}
        </div>
      ))}
    {menu && (
        <MapContextMenu
          fixed
          x={menu.x}
          y={menu.y}
          onClose={closeMenu}
          items={[
            {
              key: `clear-${menu.slot}`,
              label: `Clear ${menu.slot} bullseye`,
              onSelect: () => writeBullseye(menu.slot, null),
            },
            ...(both
              ? [{ key: 'clear-both', label: 'Clear both bullseyes', onSelect: clearBullseyes }]
              : []),
          ]}
        />
      )}
    </>
  );
}
