export type Rect = { x: number; y: number; w: number; h: number };
export type Point = { x: number; y: number };
export type ReadoutSide = 'left' | 'right';

export type SelectionLayout = {
  readoutSide: ReadoutSide;
  readoutDy: number;
  secondaryLabelSide: ReadoutSide;
  braaOffset: [number, number];
  readoutRect: Rect | null;
  braaRect: Rect | null;
  obstacles: Rect[];
};

export type LayoutInput = {
  primary: Point;
  secondary: Point | null;
  primaryTip: Point | null;
  secondaryTip: Point | null;
  readoutSize: { w: number; h: number } | null;
  braaSize: { w: number; h: number } | null;
  tipLabelSize: { w: number; h: number } | null;
  secondaryLabelWidth: number;
  prev: Pick<SelectionLayout, 'readoutSide' | 'readoutDy' | 'secondaryLabelSide' | 'braaOffset'> | null;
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
  dy: number,
  primary: Point,
  size: { w: number; h: number },
): Rect {
  const x = side === 'right' ? primary.x + READOUT_GAP_PX : primary.x - READOUT_GAP_PX - size.w;
  return { x, y: primary.y + dy - size.h / 2, w: size.w, h: size.h };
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

export const LINE_SAMPLE_PX = 6;
export const LINE_THICKNESS_PX = 8;
export const TIP_RADIUS_PX = 7;
export const TIP_LABEL_OFFSET: [number, number] = [8, -10];

export function segmentRects(from: Point, to: Point): Rect[] {
  const length = Math.hypot(to.x - from.x, to.y - from.y);
  const steps = Math.max(1, Math.ceil(length / LINE_SAMPLE_PX));
  const out: Rect[] = [];
  for (let i = 0; i <= steps; i += 1) {
    const t = i / steps;
    out.push({
      x: from.x + (to.x - from.x) * t - LINE_THICKNESS_PX / 2,
      y: from.y + (to.y - from.y) * t - LINE_THICKNESS_PX / 2,
      w: LINE_THICKNESS_PX,
      h: LINE_THICKNESS_PX,
    });
  }
  return out;
}

function squareAt(point: Point, radius: number): Rect {
  return { x: point.x - radius, y: point.y - radius, w: radius * 2, h: radius * 2 };
}

function secondaryLabelRectFor(
  side: ReadoutSide,
  secondary: Point,
  width: number,
): Rect {
  const x = side === 'right' ? secondary.x + MARKER_RADIUS_PX : secondary.x - MARKER_RADIUS_PX - 4 - width;
  return { x, y: secondary.y - ROW_HEIGHT_PX / 2 - 2, w: width + 4, h: ROW_HEIGHT_PX + 4 };
}

function pickSide(
  preferred: ReadoutSide,
  prev: ReadoutSide | null,
  rectFor: (side: ReadoutSide) => Rect,
  obstacles: Rect[],
): { side: ReadoutSide; rect: Rect } {
  const other: ReadoutSide = preferred === 'right' ? 'left' : 'right';
  const options = [prev ?? preferred, prev === null ? other : prev === preferred ? other : preferred].map(
    (side) => ({ side, rect: rectFor(side) }),
  );
  const free = options.filter((o) => !obstacles.some((ob) => intersects(o.rect, ob)));
  if (free.length) return free[0];
  return options.slice().sort((a, b) => cost(a.rect, obstacles) - cost(b.rect, obstacles))[0];
}

export function placeSelectionLabels(input: LayoutInput): SelectionLayout {
  const { primary, secondary, primaryTip, secondaryTip, readoutSize, braaSize, secondaryLabelWidth, prev } =
    input;
  const base: Rect[] = [squareAt(primary, MARKER_RADIUS_PX)];
  if (primaryTip) {
    base.push(...segmentRects(primary, primaryTip), squareAt(primaryTip, TIP_RADIUS_PX));
    if (input.tipLabelSize) {
      base.push({
        x: primaryTip.x + TIP_LABEL_OFFSET[0],
        y: primaryTip.y + TIP_LABEL_OFFSET[1] - input.tipLabelSize.h / 2,
        w: input.tipLabelSize.w,
        h: input.tipLabelSize.h,
      });
    }
  }
  const braaLine: Rect[] = [];
  let secondaryLabelSide: ReadoutSide = prev?.secondaryLabelSide ?? 'right';
  let secondaryLabelRect: Rect | null = null;
  if (secondary) {
    base.push(squareAt(secondary, MARKER_RADIUS_PX));
    if (secondaryTip) {
      base.push(...segmentRects(secondary, secondaryTip), squareAt(secondaryTip, TIP_RADIUS_PX));
    }
    braaLine.push(...segmentRects(primary, secondary).slice(3, -3));
    const awaySide: ReadoutSide = secondary.x >= primary.x ? 'right' : 'left';
    const chosen = pickSide(
      awaySide,
      prev?.secondaryLabelSide ?? null,
      (side) => secondaryLabelRectFor(side, secondary, secondaryLabelWidth),
      [...base, ...braaLine],
    );
    secondaryLabelSide = chosen.side;
    secondaryLabelRect = chosen.rect;
    base.push(secondaryLabelRect);
  }

  let readoutSide: ReadoutSide = prev?.readoutSide ?? 'right';
  let readoutDy = prev?.readoutDy ?? 0;
  let readoutRect: Rect | null = null;
  if (readoutSize) {
    const away: ReadoutSide = secondary && secondary.x >= primary.x ? 'left' : 'right';
    const sides: ReadoutSide[] = [away, away === 'left' ? 'right' : 'left'];
    const shift = readoutSize.h * 0.8;
    const options = [0, shift, -shift].flatMap((dy) =>
      sides.map((side) => ({ side, dy, rect: readoutRectFor(side, dy, primary, readoutSize) })),
    );
    const blockers = [...base.slice(1), ...braaLine];
    const isFree = (o: { rect: Rect }) => !blockers.some((ob) => intersects(o.rect, ob));
    const kept = prev
      ? options.find((o) => o.side === prev.readoutSide && o.dy === prev.readoutDy)
      : undefined;
    const chosen =
      (kept && isFree(kept) ? kept : undefined) ??
      options.find(isFree) ??
      options.slice().sort((a, b) => cost(a.rect, blockers) - cost(b.rect, blockers))[0];
    readoutSide = chosen.side;
    readoutDy = chosen.dy;
    readoutRect = chosen.rect;
  }

  const obstacles = readoutRect ? [...base, readoutRect] : base;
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
    if (prevOffset && !obstacles.some((o) => intersects(rectAt(prevOffset), o, LABEL_MARGIN_PX / 2))) {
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
    readoutDy,
    secondaryLabelSide,
    braaOffset,
    readoutRect,
    braaRect,
    obstacles: [...obstacles, ...braaLine, ...(braaRect ? [braaRect] : [])],
  };
}

export function placeTooltip(
  cursor: Point,
  size: { w: number; h: number },
  avoid: Rect[],
  bounds: { w: number; h: number } | null,
): Point {
  const gap = 14;
  const reach = [gap, gap * 3, gap * 6];
  const options: Point[] = reach.flatMap((g) => [
    { x: cursor.x + g, y: cursor.y + g },
    { x: cursor.x - g - size.w, y: cursor.y + g },
    { x: cursor.x + g, y: cursor.y - g - size.h },
    { x: cursor.x - g - size.w, y: cursor.y - g - size.h },
    { x: cursor.x + g, y: cursor.y - size.h / 2 },
    { x: cursor.x - g - size.w, y: cursor.y - size.h / 2 },
    { x: cursor.x - size.w / 2, y: cursor.y + g },
    { x: cursor.x - size.w / 2, y: cursor.y - g - size.h },
  ]);
  const fits = (p: Point) =>
    !bounds || (p.x >= 0 && p.y >= 0 && p.x + size.w <= bounds.w && p.y + size.h <= bounds.h);
  const rect = (p: Point): Rect => ({ x: p.x, y: p.y, w: size.w, h: size.h });
  const clear = options.find((p) => fits(p) && !avoid.some((a) => intersects(rect(p), a)));
  if (clear) return clear;
  const inBounds = options.filter(fits);
  const pool = inBounds.length ? inBounds : options;
  return pool.slice().sort((a, b) => cost(rect(a), avoid) - cost(rect(b), avoid))[0];
}
