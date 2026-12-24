'use client';

import React, { useEffect } from 'react';

export type MapContextMenuItem = { key: string; label: string; onSelect: () => void };

type Props = {
  x: number;
  y: number;
  items: MapContextMenuItem[];
  onClose: () => void;
};

export default function MapContextMenu({ x, y, items, onClose }: Props) {
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onClose]);
  return (
    <>
      <div
        className="absolute inset-0 z-30"
        data-testid="map-context-backdrop"
        onMouseDown={onClose}
        onContextMenu={(event) => {
          event.preventDefault();
          onClose();
        }}
      />
      <div
        role="menu"
        data-testid="map-context-menu"
        className="absolute z-40 min-w-[180px] rounded border border-cyan-500/40 bg-black/90 py-1 font-mono text-[11px] text-cyan-100 shadow-lg"
        style={{ left: x, top: y }}
      >
        {items.map((item) => (
          <button
            key={item.key}
            type="button"
            role="menuitem"
            onClick={() => {
              item.onSelect();
              onClose();
            }}
            className="block w-full px-3 py-1 text-left hover:bg-cyan-500/20"
          >
            {item.label}
          </button>
        ))}
      </div>
    </>
  );
}
