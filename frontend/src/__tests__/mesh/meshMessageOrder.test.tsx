import React from 'react';
import { cleanup, render, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { MeshtasticChannelFeed } from '@/components/map/panels/SigintPanels';
import { MSG_COLORS } from '@/components/MeshChat/types';
import {
  groupRepeatedMeshMessages,
  meshDayLabel,
  mergeMeshMessages,
  meshMessageKeys,
  meshSenderColor,
  sortMeshMessages,
} from '@/components/MeshChat/utils';

const NOW_S = 1_800_000_000;

const outOfOrder = [
  { from: '!aaaa0001', text: 'third', timestamp: NOW_S - 10 },
  { from: '!aaaa0002', text: 'first', timestamp: new Date((NOW_S - 5000) * 1000).toISOString() },
  { from: '!aaaa0003', text: 'second', timestamp: NOW_S - 600 },
];

describe('mesh message ordering helpers', () => {
  it('sorts oldest first across numeric and ISO timestamps', () => {
    expect(sortMeshMessages(outOfOrder).map((m) => m.text)).toEqual(['first', 'second', 'third']);
  });

  it('keeps the order of messages with equal timestamps', () => {
    const same = [
      { from: 'a', text: '1', timestamp: 5 },
      { from: 'b', text: '2', timestamp: 5 },
    ];
    expect(sortMeshMessages(same).map((m) => m.text)).toEqual(['1', '2']);
  });

  it('derives keys from content so a new message does not change older keys', () => {
    const sorted = sortMeshMessages(outOfOrder);
    const before = meshMessageKeys(sorted);
    const after = meshMessageKeys(
      sortMeshMessages([...outOfOrder, { from: '!bbbb0001', text: 'fourth', timestamp: NOW_S }]),
    );
    expect(after.slice(0, 3)).toEqual(before);
    expect(new Set(after).size).toBe(after.length);
  });

  it('keeps keys unique for identical messages', () => {
    const dup = [
      { from: 'a', text: 'hi', timestamp: 5 },
      { from: 'a', text: 'hi', timestamp: 5 },
    ];
    const keys = meshMessageKeys(dup);
    expect(new Set(keys).size).toBe(2);
  });

  it('colours by sender, not by row position', () => {
    expect(meshSenderColor('!aaaa0001')).toBe(meshSenderColor('!aaaa0001'));
    expect(MSG_COLORS).toContain(meshSenderColor('!aaaa0001'));
  });
});

describe('mesh message store helpers', () => {
  it('collapses repeats from one station into a single row positioned by the first occurrence', () => {
    const repeats = [
      { from: 'a', text: 'ping', timestamp: 10 },
      { from: 'b', text: 'hello', timestamp: 20 },
      { from: 'a', text: 'ping', timestamp: 30 },
      { from: 'a', text: 'ping', timestamp: 40 },
    ];
    const groups = groupRepeatedMeshMessages(sortMeshMessages(repeats));
    expect(groups.map((g) => [g.message.text, g.count])).toEqual([
      ['ping', 3],
      ['hello', 1],
    ]);
    expect(groups[0].latest).toBe(40);
  });

  it('keeps the same text from different stations apart', () => {
    const groups = groupRepeatedMeshMessages([
      { from: 'a', text: 'hi', timestamp: 1 },
      { from: 'b', text: 'hi', timestamp: 2 },
    ]);
    expect(groups).toHaveLength(2);
  });

  it('merges a poll into existing messages without losing or duplicating any', () => {
    const first = sortMeshMessages(outOfOrder);
    const merged = mergeMeshMessages(first, [
      outOfOrder[0],
      { from: '!bbbb0001', text: 'fourth', timestamp: NOW_S },
    ]);
    expect(merged.map((m) => m.text)).toEqual(['first', 'second', 'third', 'fourth']);
  });

  it('returns the same array when a poll brings nothing new', () => {
    const first = sortMeshMessages(outOfOrder);
    expect(mergeMeshMessages(first, outOfOrder)).toBe(first);
  });

  it('labels a day from either timestamp form', () => {
    expect(meshDayLabel(NOW_S)).toBe(meshDayLabel(new Date(NOW_S * 1000).toISOString()));
    expect(meshDayLabel(undefined)).toBe('');
  });
});

describe('node panel channel feed order', () => {
  beforeEach(() => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string) => ({
        ok: true,
        json: async () => (url.includes('/api/mesh/messages') ? outOfOrder : {}),
      })),
    );
  });
  afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
  });

  it('renders messages oldest to newest', async () => {
    render(<MeshtasticChannelFeed region="EU_868" channel="LongFast" />);
    await waitFor(() => screen.getByText('first'));
    const rows = ['first', 'second', 'third'].map((t) => screen.getByText(t));
    for (let i = 0; i < rows.length - 1; i += 1) {
      expect(
        rows[i].compareDocumentPosition(rows[i + 1]) & Node.DOCUMENT_POSITION_FOLLOWING,
      ).toBeTruthy();
    }
  });
});

describe('node panel channel feed repeats and days', () => {
  afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
  });

  it('shows repeated messages once with a count and a day separator', async () => {
    const data = [
      { from: '!aaaa0001', text: 'beacon', timestamp: NOW_S - 90000 },
      { from: '!aaaa0001', text: 'beacon', timestamp: NOW_S - 60 },
      { from: '!aaaa0002', text: 'other', timestamp: NOW_S - 30 },
    ];
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string) => ({
        ok: true,
        json: async () => (url.includes('/api/mesh/messages') ? data : {}),
      })),
    );
    render(<MeshtasticChannelFeed region="EU_868" channel="LongFast" />);
    await waitFor(() => screen.getByText('beacon'));
    expect(screen.getAllByText('beacon')).toHaveLength(1);
    expect(screen.getByText('×2')).toBeTruthy();
    expect(screen.getAllByRole('separator').length).toBeGreaterThanOrEqual(1);
  });
});
