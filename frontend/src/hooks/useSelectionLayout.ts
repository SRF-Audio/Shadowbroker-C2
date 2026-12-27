import { useEffect, useMemo, useRef, useState, type RefObject } from 'react';
import type { MapRef } from 'react-map-gl/maplibre';
import {
  placeSelectionLabels,
  textBox,
  type Rect,
  type SelectionLayout,
} from '@/lib/labelLayout';

export const BRAA_LABEL_MAX_CHARS = 40;
export const READOUT_MAX_CHARS = 12;

type Args = {
  mapRef: RefObject<MapRef | null>;
  primary: [number, number] | null;
  secondary: [number, number] | null;
  readoutRows: number;
  secondaryLabel: string;
};

export type SelectionLayoutResult = {
  layout: SelectionLayout | null;
  obstaclesRef: RefObject<Rect[]>;
};

export function useSelectionLayout({
  mapRef,
  primary,
  secondary,
  readoutRows,
  secondaryLabel,
}: Args): SelectionLayoutResult {
  const [viewTick, setViewTick] = useState(0);
  const prevRef = useRef<SelectionLayout | null>(null);
  const obstaclesRef = useRef<Rect[]>([]);
  const active = Boolean(primary);

  useEffect(() => {
    const map = mapRef.current?.getMap();
    if (!map || !active) return undefined;
    let frame: number | null = null;
    const bump = () => {
      if (frame !== null) return;
      frame = requestAnimationFrame(() => {
        frame = null;
        setViewTick((tick) => tick + 1);
      });
    };
    map.on('move', bump);
    return () => {
      map.off('move', bump);
      if (frame !== null) cancelAnimationFrame(frame);
    };
  }, [mapRef, active]);

  const layout = useMemo(() => {
    void viewTick;
    const map = mapRef.current?.getMap();
    if (!map || !primary) {
      prevRef.current = null;
      return null;
    }
    const p = map.project(primary);
    const s = secondary ? map.project(secondary) : null;
    const next = placeSelectionLabels({
      primary: { x: p.x, y: p.y },
      secondary: s ? { x: s.x, y: s.y } : null,
      readoutSize: readoutRows > 0 ? textBox(READOUT_MAX_CHARS, readoutRows, 6, 6) : null,
      braaSize: s ? textBox(BRAA_LABEL_MAX_CHARS, 1, 4, 2) : null,
      secondaryLabelWidth: secondaryLabel.length * 6.2,
      prev: prevRef.current,
    });
    prevRef.current = next;
    return next;
  }, [mapRef, primary, secondary, readoutRows, secondaryLabel, viewTick]);

  useEffect(() => {
    obstaclesRef.current = layout?.obstacles ?? [];
  }, [layout]);

  return { layout, obstaclesRef };
}
