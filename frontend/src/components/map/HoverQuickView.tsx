'use client';

import { forwardRef, useImperativeHandle, useState, type RefObject } from 'react';
import { placeTooltip, textBox, type Rect } from '@/lib/labelLayout';
import { hoverRowText, type HoverSummary } from './hoverSummary';

export type HoverTip = { x: number; y: number; summary: HoverSummary; bullseye?: string | null };

export type HoverQuickViewHandle = { update: (tip: HoverTip | null) => void };

type Props = { avoidRef?: RefObject<Rect[]> };

const HoverQuickView = forwardRef<HoverQuickViewHandle, Props>(function HoverQuickView({ avoidRef }, ref) {
  const [tip, setTip] = useState<HoverTip | null>(null);
  useImperativeHandle(ref, () => ({ update: setTip }), []);
  if (!tip) return null;
  const rows = tip.summary.rows.map((row) => hoverRowText(row));
  if (tip.bullseye) rows.push(tip.bullseye);
  if (tip.summary.more > 0) rows.push(`+${tip.summary.more} more`);
  const chars = Math.max(0, ...rows.map((text) => text.length));
  const size = textBox(chars, rows.length, 8, 4);
  size.w = Math.min(260, size.w);
  const at = placeTooltip({ x: tip.x, y: tip.y }, size, avoidRef?.current ?? [], null);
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
      {tip.bullseye && <div className="truncate text-amber-300">{tip.bullseye}</div>}
      {tip.summary.more > 0 && <div className="text-cyan-300/70">+{tip.summary.more} more</div>}
    </div>
  );
});

export default HoverQuickView;
