import React from 'react';
import { createPortal } from 'react-dom';
import { useMap } from 'react-map-gl/maplibre';

export type ModelPoint = (id: string) => { x: number; y: number; r: number } | null;

export type ModelLabel = {
  key: string;
  ids: string[];
  node: React.ReactNode;
};

const CLASH_X = 96;
const CLASH_Y = 18;
const MIN_DROP = 10;
const EDGE_GAP = 2;

export function placeModelLabels(
  labels: readonly Pick<ModelLabel, 'ids'>[],
  pointOf: ModelPoint,
): ({ x: number; y: number } | null)[] {
  const kept: { x: number; y: number }[] = [];
  return labels.map(({ ids }) => {
    let p: ReturnType<ModelPoint> = null;
    for (const id of ids) if (id && (p = pointOf(id))) break;
    if (!p) return null;
    const at = { x: Math.round(p.x), y: Math.round(p.y + Math.max(MIN_DROP, p.r + EDGE_GAP)) };
    if (kept.some((q) => Math.abs(q.x - at.x) < CLASH_X && Math.abs(q.y - at.y) < CLASH_Y)) return null;
    kept.push(at);
    return at;
  });
}

export function ModelLabels({ labels, pointOf }: { labels: ModelLabel[]; pointOf: ModelPoint }) {
  const { current: mapRef } = useMap();
  const map = mapRef?.getMap?.();
  const nodes = React.useRef(new Map<string, HTMLDivElement>());
  const latest = React.useRef({ labels, pointOf });

  const place = React.useCallback(() => {
    const { labels: list, pointOf: at } = latest.current;
    placeModelLabels(list, at).forEach((p, i) => {
      const el = nodes.current.get(list[i].key);
      if (!el) return;
      el.style.display = p ? '' : 'none';
      if (p) el.style.transform = `translate(${p.x}px, ${p.y}px) translateX(-50%)`;
    });
  }, []);

  React.useLayoutEffect(() => {
    latest.current = { labels, pointOf };
    place();
  }, [labels, pointOf, place]);

  React.useEffect(() => {
    if (!map) return;
    map.on('render', place);
    return () => {
      map.off('render', place);
    };
  }, [map, place]);

  if (!map) return null;
  return createPortal(
    labels.map(({ key, node }) => (
      <div
        key={key}
        ref={(el) => {
          if (el) nodes.current.set(key, el);
          else nodes.current.delete(key);
        }}
        style={{ position: 'absolute', left: 0, top: 0, zIndex: 2, pointerEvents: 'none', display: 'none' }}
      >
        {node}
      </div>
    )),
    map.getCanvasContainer(),
  );
}
