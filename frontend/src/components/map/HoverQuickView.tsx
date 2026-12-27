'use client';

import { forwardRef, useImperativeHandle, useState } from 'react';
import { hoverRowText, type HoverSummary } from './hoverSummary';

export type HoverTip = { x: number; y: number; summary: HoverSummary; bullseye?: string[] };

export type HoverQuickViewHandle = { update: (tip: HoverTip | null) => void };

const HoverQuickView = forwardRef<HoverQuickViewHandle>(function HoverQuickView(_props, ref) {
  const [tip, setTip] = useState<HoverTip | null>(null);
  useImperativeHandle(ref, () => ({ update: setTip }), []);
  if (!tip) return null;
  return (
    <div
      role="tooltip"
      className="pointer-events-none absolute z-30 max-w-[260px] rounded border border-cyan-500/40 bg-black/85 px-2 py-1 font-mono text-[10px] leading-snug text-cyan-100 shadow-lg"
      style={{ left: tip.x + 14, top: tip.y + 14 }}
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
