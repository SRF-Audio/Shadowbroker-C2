'use client';

import { forwardRef, useImperativeHandle, useState } from 'react';
import { placeTooltip, textBox, type Rect } from '@/lib/labelLayout';
import { hoverRowText, type HoverSummary } from './hoverSummary';

export type HoverTip = { x: number; y: number; summary: HoverSummary; bullseye?: string[] };

export type HoverQuickViewHandle = { update: (tip: HoverTip | null) => void };

type Props = { avoid?: Rect[] };

const HoverQuickView = forwardRef<HoverQuickViewHandle, Props>(function HoverQuickView({ avoid }, ref) {
  const [tip, setTip] = useState<HoverTip | null>(null);
  useImperativeHandle(ref, () => ({ update: setTip }), []);
  if (!tip) return null;
  const rows = tip.summary.rows.map((row) => hoverRowText(row));
  if (tip.bullseye) rows.push(...tip.bullseye);
  if (tip.summary.more > 0) rows.push(`+${tip.summary.more} more`);
  const chars = Math.max(0, ...rows.map((text) => text.length));
  const size = { w: Math.min(260, textBox(chars, 0, 9, 0).w), h: rows.length * 14 + 12 };
  const at = placeTooltip({ x: tip.x, y: tip.y }, size, avoid ?? [], null);
  return (
    <div
      role="tooltip"
      className="pointer-events-none absolute z-30 max-w-[260px] rounded border border-cyan-500/40 bg-black/85 px-2 py-1 font-mono text-[10px] leading-snug text-cyan-100 shadow-lg"
      style={{ left: at.x, top: at.y }}
    >
      {tip.summary.rows.map((row) => (
        <div key={row.key} className="truncate">
          {hoverRowText(row)}
        </div>
      ))}
      {tip.bullseye?.map((line) => (
        <div key={line} className="truncate text-amber-300">
          {line}
        </div>
      ))}
      {tip.summary.more > 0 && <div className="text-cyan-300/70">+{tip.summary.more} more</div>}
    </div>
  );
});

export default HoverQuickView;
