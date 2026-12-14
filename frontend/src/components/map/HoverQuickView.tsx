import { hoverRowText, type HoverSummary } from './hoverQuickView';

export type HoverTip = { x: number; y: number; summary: HoverSummary };

export default function HoverQuickView({ tip }: { tip: HoverTip }) {
  const rows = tip.summary.rows.filter((row) => hoverRowText(row) !== '');
  if (rows.length === 0) return null;
  return (
    <div
      role="tooltip"
      className="pointer-events-none absolute z-30 max-w-[260px] rounded border border-cyan-500/40 bg-black/85 px-2 py-1 font-mono text-[10px] leading-snug text-cyan-100 shadow-lg"
      style={{ left: tip.x + 14, top: tip.y + 14 }}
    >
      {rows.map((row) => (
        <div key={row.key} className="truncate">
          {hoverRowText(row)}
        </div>
      ))}
      {tip.summary.more > 0 && <div className="text-cyan-300/70">+{tip.summary.more} more</div>}
    </div>
  );
}
