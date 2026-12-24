'use client';

import React, { useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import * as maplibregl from 'maplibre-gl';
import { hudRects } from '@/components/map/hudRects';
import type { Rect } from '@/components/map/popupAvoidance';
import { santaAt, type SantaTrip } from './santaRoute';
import { SantaSleigh, SHAPE, SLEIGH_AT, TEAM_REACH } from './SantaSleigh';

const RAD = Math.PI / 180;
const DRAWN_CLIMB = 7;
const STEEPEST = 62;

export function sleighSize(map: maplibregl.Map, zoom: number): number {
  const { clientWidth, clientHeight } = map.getContainer();
  const [small, large] = clientWidth <= 820 || clientHeight <= 520 ? [210, 330] : [340, 540];
  return Math.round(small + (large - small) * Math.min(1, Math.max(0, (zoom - 2) / 4)));
}

export function santaPose(dx: number, dy: number, wasFlipped: boolean): { flip: boolean; tilt: number } {
  const flip = Math.abs(dx) < 0.08 * Math.hypot(dx, dy) ? wasFlipped : dx < 0;
  const climb = Math.atan2(-dy, Math.abs(dx)) / RAD;
  return { flip, tilt: -Math.max(-STEEPEST, Math.min(STEEPEST, climb - DRAWN_CLIMB)) };
}

export function santaSpot(view: Rect, panels: Rect[], size: number, course: number): { x: number; y: number } {
  const [dx, dy] = [Math.sin(course), -Math.cos(course)];
  const reach = size * TEAM_REACH;
  const ideal = {
    x: (view.left + view.right - dx * reach) / 2,
    y: (view.top + view.bottom - dy * reach) / 2,
  };
  const covered = (x: number, y: number, half: number) =>
    x - half < view.left || x + half > view.right || y - half < view.top || y + half > view.bottom ||
    panels.some((p) => x - half < p.right && x + half > p.left && y - half < p.bottom && y + half > p.top);

  const sleigh = size * 0.22;
  let best = ideal;
  let bestCost = Infinity;
  for (let x = view.left + sleigh; x <= view.right - sleigh; x += 12) {
    for (let y = view.top + sleigh; y <= view.bottom - sleigh; y += 12) {
      if (covered(x, y, sleigh)) continue;
      let cost = Math.hypot(x - ideal.x, y - ideal.y);
      for (const along of [0.4, 0.6, 0.8, 1]) {
        if (covered(x + dx * reach * along, y + dy * reach * along, size * 0.06)) cost += 200;
      }
      if (cost < bestCost) [best, bestCost] = [{ x, y }, cost];
    }
  }
  return best;
}

export function flyToSanta(map: maplibregl.Map, trip: SantaTrip): void {
  requestAnimationFrame(() => {
    const santa = santaAt(trip, Date.now());
    const zoom = Math.max(3.2, Math.min(map.getZoom(), 5));
    const view = map.getContainer().getBoundingClientRect();
    const course = santa.phase === 'waiting' ? Math.PI / 2 : (santa.heading - map.getBearing()) * RAD;
    const notices = [...document.querySelectorAll('.sb-scalebar, .sb-offline-toast')].map((el) => el.getBoundingClientRect());
    const spot = santaSpot(view, [...hudRects(), ...notices], sleighSize(map, zoom), course);
    map.flyTo({
      center: [santa.lng, santa.lat],
      zoom,
      offset: [spot.x - (view.left + view.right) / 2, spot.y - (view.top + view.bottom) / 2],
      duration: 2600,
    });
  });
}

export function SantaMarker({
  map,
  trip,
  label,
  clicksPassThrough,
  onOpen,
  onAway,
  onFail,
}: {
  map: maplibregl.Map;
  trip: SantaTrip;
  label: string;
  clicksPassThrough: boolean;
  onOpen: () => void;
  onAway: (away: boolean) => void;
  onFail: () => void;
}) {
  const [holder] = useState(() => {
    const el = document.createElement('div');
    el.className = 'sb-santa-marker';
    return el;
  });
  const [away, setAway] = useState(false);
  const calls = useRef({ onOpen, onAway, onFail });
  useEffect(() => {
    calls.current = { onOpen, onAway, onFail };
  });

  useEffect(() => {
    let pressed = [0, 0];
    const press = (e: PointerEvent) => {
      pressed = [e.clientX, e.clientY];
    };
    const click = (e: MouseEvent) => {
      e.stopPropagation();
      if (Math.hypot(e.clientX - pressed[0], e.clientY - pressed[1]) < 6) calls.current.onOpen();
    };
    holder.addEventListener('pointerdown', press);
    holder.addEventListener('click', click);
    return () => {
      holder.removeEventListener('pointerdown', press);
      holder.removeEventListener('click', click);
    };
  }, [holder]);

  useEffect(() => {
    const first = santaAt(trip, Date.now());
    const marker = new maplibregl.Marker({ element: holder, opacityWhenCovered: '0', subpixelPositioning: true })
      .setLngLat([first.lng, first.lat])
      .addTo(map);

    let timer = 0;
    let last = 0;
    let gone: boolean | null = null;
    let flip = false;
    const place = (): number => {
      const santa = santaAt(trip, Date.now());
      marker.setLngLat([santa.lng, santa.lat]);
      const size = sleighSize(map, map.getZoom());
      holder.style.setProperty('--sb-santa-size', `${size}px`);

      const { clientWidth: w, clientHeight: h } = map.getContainer();
      const at = marker.getLngLat();
      const from = map.project(at);
      const out =
        from.x < -size || from.x > w + size || from.y < -size || from.y > h + size ||
        holder.classList.contains('maplibregl-marker-covered');
      if (out !== gone) {
        gone = out;
        setAway(out);
        calls.current.onAway(out);
      }
      if (out) return 1000;

      if (santa.phase === 'waiting') {
        const parked = santaPose(1, 0, false);
        holder.style.setProperty('--sb-santa-pose', `rotate(${parked.tilt}deg)`);
        return 500;
      }

      const step = 0.05;
      const to = map.project([
        at.lng + (Math.sin(santa.heading * RAD) * step) / Math.max(0.05, Math.cos(at.lat * RAD)),
        at.lat + Math.cos(santa.heading * RAD) * step,
      ]);
      const [dx, dy] = [to.x - from.x, to.y - from.y];
      const length = Math.hypot(dx, dy);
      if (!Number.isFinite(length) || length < 1e-6) return 500;
      const facing = santaPose(dx, dy, flip);
      flip = facing.flip;
      holder.style.setProperty('--sb-santa-pose', `scaleX(${flip ? -1 : 1}) rotate(${facing.tilt.toFixed(1)}deg)`);
      const pixelsPerSecond = (santa.speedKmh / 3600 / (step * 111.2)) * length;
      return Math.min(500, Math.max(33, 500 / Math.max(1, pixelsPerSecond)));
    };
    const tick = () => {
      window.clearTimeout(timer);
      last = performance.now();
      try {
        timer = window.setTimeout(tick, place());
      } catch (error) {
        console.warn('Santa stopped', error);
        calls.current.onFail();
      }
    };
    const moved = () => {
      if (performance.now() - last > 100) tick();
    };
    tick();
    map.on('move', moved);
    map.on('resize', moved);
    return () => {
      window.clearTimeout(timer);
      map.off('move', moved);
      map.off('resize', moved);
      marker.remove();
    };
  }, [map, trip, holder]);

  if (away) return null;
  return createPortal(
    <div
      className="sb-santa-turn"
      data-through={clicksPassThrough}
      style={{
        left: `calc(var(--sb-santa-size, 320px) * ${-SLEIGH_AT.x})`,
        top: `calc(var(--sb-santa-size, 320px) * ${-SLEIGH_AT.y * SHAPE})`,
        transformOrigin: `${SLEIGH_AT.x * 100}% ${SLEIGH_AT.y * 100}%`,
      }}
    >
      <SantaSleigh label={label} />
    </div>,
    holder,
  );
}
