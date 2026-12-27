import { describe, expect, it } from 'vitest';
import {
  intersects,
  segmentRects,
  placeSelectionLabels,
  placeTooltip,
  textBox,
  type LayoutInput,
  type Rect,
} from '@/lib/labelLayout';

const readoutSize = textBox(12, 3, 6, 6);
const braaSize = textBox(40, 1, 4, 2);

function layoutFor(dx: number, dy: number, prev: LayoutInput['prev'] = null) {
  return placeSelectionLabels({
    primary: { x: 500, y: 400 },
    secondary: { x: 500 + dx, y: 400 + dy },
    readoutSize,
    braaSize,
    primaryTip: null,
    secondaryTip: null,
    tipLabelSize: null,
    secondaryLabelWidth: 40,
    prev,
  });
}

describe('placeSelectionLabels', () => {
  it.each([
    ['east', 70, 0],
    ['west', -70, 0],
    ['north', 0, -70],
    ['south', 0, 70],
    ['north-east', 50, -50],
    ['south-west', -50, 50],
  ])('keeps the labels apart with the secondary to the %s', (_name, dx, dy) => {
    const layout = layoutFor(dx, dy);
    expect(layout.readoutRect && layout.braaRect).toBeTruthy();
    expect(intersects(layout.readoutRect as Rect, layout.braaRect as Rect)).toBe(false);
  });

  it('puts the readout on the side away from a secondary to its right', () => {
    expect(layoutFor(70, 0).readoutSide).toBe('left');
    expect(layoutFor(-70, 0).readoutSide).toBe('right');
  });

  it('leaves the BRAA label centred when nothing is in the way', () => {
    expect(layoutFor(600, 0).braaOffset).toEqual([0, 0]);
  });

  it('keeps the previous placement while it is still free', () => {
    const first = layoutFor(70, 10);
    const second = layoutFor(72, 12, first);
    expect(second.readoutSide).toBe(first.readoutSide);
    expect(second.braaOffset).toEqual(first.braaOffset);
  });

  it('reports nothing for the readout when it has no size', () => {
    const layout = placeSelectionLabels({
      primary: { x: 0, y: 0 },
      secondary: null,
      readoutSize: null,
      braaSize: null,
      primaryTip: null,
      secondaryTip: null,
      tipLabelSize: null,
      secondaryLabelWidth: 0,
      prev: null,
    });
    expect(layout.obstacles).toHaveLength(1);
  });
});

describe('vectors and secondary label', () => {
  const tipSize = textBox(14, 1, 4, 1);
  const withVectors = (secondary: { x: number; y: number }, tip: { x: number; y: number }) =>
    placeSelectionLabels({
      primary: { x: 500, y: 400 },
      secondary,
      primaryTip: tip,
      secondaryTip: { x: secondary.x + 60, y: secondary.y - 40 },
      readoutSize,
      braaSize,
      tipLabelSize: tipSize,
      secondaryLabelWidth: 40,
      prev: null,
    });

  it('keeps the box clear of the primary vector and its label', () => {
    for (const secondary of [
      { x: 570, y: 400 },
      { x: 430, y: 400 },
      { x: 500, y: 330 },
      { x: 500, y: 470 },
    ]) {
      const layout = withVectors(secondary, { x: 560, y: 360 });
      const box = layout.readoutRect as Rect;
      const clear = segmentRects({ x: 500, y: 400 }, { x: 560, y: 360 }).every(
        (r) => !intersects(box, r),
      );
      expect(clear).toBe(true);
    }
  });

  it('puts the secondary callsign on the side away from the primary', () => {
    expect(withVectors({ x: 430, y: 400 }, { x: 560, y: 360 }).secondaryLabelSide).toBe('left');
    expect(withVectors({ x: 570, y: 400 }, { x: 560, y: 360 }).secondaryLabelSide).toBe('right');
  });

  it('lists the vectors among the obstacles a tooltip avoids', () => {
    const layout = withVectors({ x: 570, y: 400 }, { x: 560, y: 360 });
    expect(layout.obstacles.some((r) => intersects(r, { x: 530, y: 380, w: 2, h: 2 }))).toBe(true);
  });
});

describe('placeTooltip', () => {
  const size = { w: 100, h: 40 };

  it('uses the default corner when it is clear', () => {
    expect(placeTooltip({ x: 100, y: 100 }, size, [], null)).toEqual({ x: 114, y: 114 });
  });

  it('flips away from a label under the default corner', () => {
    const avoid: Rect[] = [{ x: 110, y: 110, w: 80, h: 50 }];
    const at = placeTooltip({ x: 100, y: 100 }, size, avoid, null);
    expect(intersects({ ...at, ...size }, avoid[0])).toBe(false);
  });
});
