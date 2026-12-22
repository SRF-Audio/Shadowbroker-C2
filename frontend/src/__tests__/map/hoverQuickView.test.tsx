import React, { createRef } from 'react';
import { act, cleanup, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it } from 'vitest';
import HoverQuickView, { type HoverQuickViewHandle } from '@/components/map/HoverQuickView';
import { HOVER_ROW_CAP, hoverRowText, summarizeHover } from '@/components/map/hoverSummary';

function feature(layer: string, props: Record<string, unknown>) {
  return { layer: { id: layer }, properties: props };
}

afterEach(cleanup);

describe('summarizeHover', () => {
  it('returns null with nothing under the cursor', () => {
    expect(summarizeHover([])).toBeNull();
    expect(summarizeHover(undefined)).toBeNull();
  });

  it('shows type and id as given by the data', () => {
    const summary = summarizeHover([feature('ships-layer', { type: 'ship', id: '123' })]);
    expect(summary?.rows.map(hoverRowText)).toEqual(['ship 123']);
  });

  it('caps rows and reports the overflow', () => {
    const many = Array.from({ length: 11 }, (_, i) => feature('ships-layer', { type: 'ship', id: String(i) }));
    const summary = summarizeHover(many);
    expect(summary?.rows).toHaveLength(HOVER_ROW_CAP);
    expect(summary?.more).toBe(3);
  });

  it('collapses a cluster to one row and drops duplicates', () => {
    const summary = summarizeHover([
      feature('ships-clusters-layer', { cluster: true, point_count: 5, cluster_id: 1 }),
      feature('ships-layer', { type: 'ship', id: 'a' }),
      feature('ships-layer', { type: 'ship', id: 'a' }),
    ]);
    expect(summary?.rows.map(hoverRowText)).toEqual(['5 items, click to zoom', 'ship a']);
  });

  it('ignores features that carry no type or id', () => {
    expect(summarizeHover([feature('x', {})])).toBeNull();
  });
});

describe('HoverQuickView', () => {
  it('shows rows near the cursor and clears on null', () => {
    const ref = createRef<HoverQuickViewHandle>();
    render(<HoverQuickView ref={ref} />);
    expect(screen.queryByRole('tooltip')).toBeNull();
    const summary = summarizeHover([feature('ships-layer', { type: 'ship', id: '123' })])!;
    act(() => ref.current!.update({ x: 10, y: 20, summary }));
    const tip = screen.getByRole('tooltip');
    expect(tip.textContent).toContain('ship 123');
    expect(tip.style.left).toBe('24px');
    act(() => ref.current!.update(null));
    expect(screen.queryByRole('tooltip')).toBeNull();
  });
});
