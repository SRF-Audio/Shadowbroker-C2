export type Rect = { x: number; y: number; w: number; h: number };
export type Point = { x: number; y: number };
export type ReadoutSide = 'left' | 'right';

export type SelectionLayout = {
  readoutSide: ReadoutSide;
  braaOffset: [number, number];
  readoutRect: Rect | null;
  braaRect: Rect | null;
  obstacles: Rect[];
};

export type LayoutInput = {
  primary: Point;
  secondary: Point | null;
  readoutSize: { w: number; h: number } | null;
  braaSize: { w: number; h: number } | null;
  secondaryLabelWidth: number;
  prev: Pick<SelectionLayout, 'readoutSide' | 'braaOffset'> | null;
};

export const CHAR_WIDTH_PX = 6.2;
export const ROW_HEIGHT_PX = 12;
export const READOUT_GAP_PX = 16;
export const MARKER_RADIUS_PX = 14;
export const BRAA_STEP_PX = 18;
export const LABEL_MARGIN_PX = 4;

export function intersects(a: Rect, b: Rect, margin = 0): boolean {
  return (
    a.x < b.x + b.w + margin &&
    a.x + a.w + margin > b.x &&
    a.y < b.y + b.h + margin &&
    a.y + a.h + margin > b.y
  );
}

export function overlapArea(a: Rect, b: Rect): number {
  const w = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x);
  const h = Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y);
  return w > 0 && h > 0 ? w * h : 0;
}

export function textBox(chars: number, rows: number, padX: number, padY: number) {
  return { w: chars * CHAR_WIDTH_PX + padX * 2, h: rows * ROW_HEIGHT_PX + padY * 2 };
}

function readoutRectFor(
  side: ReadoutSide,
  primary: Point,
  size: { w: number; h: number },
): Rect {
  const x = side === 'right' ? primary.x + READOUT_GAP_PX : primary.x - READOUT_GAP_PX - size.w;
  return { x, y: primary.y - size.h / 2, w: size.w, h: size.h };
}

function cost(rect: Rect, obstacles: Rect[]): number {
  return obstacles.reduce((sum, o) => sum + overlapArea(rect, o), 0);
}

function braaCandidates(braaSize: { w: number; h: number }): [number, number][] {
  const dxStep = braaSize.w / 2 + BRAA_STEP_PX;
  const out: [number, number][] = [];
  for (let iy = -4; iy <= 4; iy += 1) {
    for (let ix = -1; ix <= 1; ix += 1) {
      out.push([ix * dxStep, iy * BRAA_STEP_PX]);
    }
  }
  return out.sort((a, b) => Math.hypot(a[0], a[1]) - Math.hypot(b[0], b[1]));
}

export function placeSelectionLabels(input: LayoutInput): SelectionLayout {
  const { primary, secondary, readoutSize, braaSize, secondaryLabelWidth, prev } = input;
  const fixed: Rect[] = [
    {
      x: primary.x - MARKER_RADIUS_PX,
      y: primary.y - MARKER_RADIUS_PX,
      w: MARKER_RADIUS_PX * 2,
      h: MARKER_RADIUS_PX * 2,
    },
  ];
  if (secondary) {
    fixed.push({
      x: secondary.x - MARKER_RADIUS_PX,
      y: secondary.y - MARKER_RADIUS_PX,
      w: MARKER_RADIUS_PX * 2 + 4 + secondaryLabelWidth,
      h: MARKER_RADIUS_PX * 2,
    });
  }

  let readoutSide: ReadoutSide = prev?.readoutSide ?? 'right';
  let readoutRect: Rect | null = null;
  if (readoutSize) {
    const sideRects = (['right', 'left'] as const).map((side) => ({
      side,
      rect: readoutRectFor(side, primary, readoutSize),
    }));
    const secondaryOnly = fixed.slice(1);
    const free = sideRects.filter((s) => !secondaryOnly.some((o) => intersects(s.rect, o)));
    const kept = free.find((s) => s.side === readoutSide);
    const chosen =
      kept ??
      free[0] ??
      sideRects.slice().sort((a, b) => cost(a.rect, secondaryOnly) - cost(b.rect, secondaryOnly))[0];
    readoutSide = chosen.side;
    readoutRect = chosen.rect;
  }

  const obstacles = readoutRect ? [...fixed, readoutRect] : fixed;
  let braaOffset: [number, number] = [0, 0];
  let braaRect: Rect | null = null;
  if (secondary && braaSize) {
    const mid = { x: (primary.x + secondary.x) / 2, y: (primary.y + secondary.y) / 2 };
    const rectAt = (offset: [number, number]): Rect => ({
      x: mid.x + offset[0] - braaSize.w / 2,
      y: mid.y + offset[1] - braaSize.h / 2,
      w: braaSize.w,
      h: braaSize.h,
    });
    const prevOffset = prev?.braaOffset ?? null;
    const prevFree =
      prevOffset && !obstacles.some((o) => intersects(rectAt(prevOffset), o, LABEL_MARGIN_PX / 2));
    if (prevOffset && prevFree) {
      braaOffset = prevOffset;
    } else {
      const candidates = braaCandidates(braaSize);
      const free = candidates.find(
        (c) => !obstacles.some((o) => intersects(rectAt(c), o, LABEL_MARGIN_PX)),
      );
      braaOffset =
        free ??
        candidates.slice().sort((a, b) => cost(rectAt(a), obstacles) - cost(rectAt(b), obstacles))[0];
    }
    braaRect = rectAt(braaOffset);
  }

  return {
    readoutSide,
    braaOffset,
    readoutRect,
    braaRect,
    obstacles: [readoutRect, braaRect].filter((r): r is Rect => r !== null),
  };
}

export function placeTooltip(
  cursor: Point,
  size: { w: number; h: number },
  avoid: Rect[],
  bounds: { w: number; h: number } | null,
): Point {
  const gap = 14;
  const options: Point[] = [
    { x: cursor.x + gap, y: cursor.y + gap },
    { x: cursor.x - gap - size.w, y: cursor.y + gap },
    { x: cursor.x + gap, y: cursor.y - gap - size.h },
    { x: cursor.x - gap - size.w, y: cursor.y - gap - size.h },
  ];
  const fits = (p: Point) =>
    !bounds || (p.x >= 0 && p.y >= 0 && p.x + size.w <= bounds.w && p.y + size.h <= bounds.h);
  const rect = (p: Point): Rect => ({ x: p.x, y: p.y, w: size.w, h: size.h });
  const clear = options.find((p) => fits(p) && !avoid.some((a) => intersects(rect(p), a)));
  if (clear) return clear;
  const inBounds = options.filter(fits);
  const pool = inBounds.length ? inBounds : options;
  return pool.slice().sort((a, b) => cost(rect(a), avoid) - cost(rect(b), avoid))[0];
}
