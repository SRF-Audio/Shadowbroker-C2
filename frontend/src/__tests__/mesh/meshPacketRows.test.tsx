import React from 'react';
import * as fs from 'node:fs';
import * as path from 'node:path';
import { cleanup, render, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';

import { MeshtasticChannelFeed } from '@/components/map/panels/SigintPanels';

function source(relative: string): string {
  return fs.readFileSync(path.resolve(__dirname, relative), 'utf-8');
}

describe('non-text packet rows', () => {
  afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
  });

  it('keeps packets out of the node panel feed', async () => {
    const fetchMock = vi.fn(async () => ({ ok: true, json: async () => [] }));
    vi.stubGlobal('fetch', fetchMock);
    render(<MeshtasticChannelFeed region="EU_868" channel="LongFast" />);
    await waitFor(() => expect(fetchMock).toHaveBeenCalled());
    const url = String((fetchMock.mock.calls as unknown[][])[0][0]);
    expect(url).toContain('include_packets=0');
  });

  it('polls with include_packets=0 only while the toggle is off', () => {
    const controller = source('../../components/MeshChat/useMeshChatController.ts');
    expect(controller).toMatch(/useState\(true\)/);
    expect(controller.match(/if \(!showMeshPackets\) params\.set\('include_packets', '0'\)/g)).toHaveLength(2);
  });

  it('offers a PACKETS toggle and mutes packet rows in the channel view', () => {
    const view = source('../../components/MeshChat/index.tsx');
    expect(view).toContain('PACKETS');
    expect(view).toMatch(/aria-pressed=\{showMeshPackets\}/);
    expect(view).toMatch(/m\.kind && m\.kind !== 'text'/);
  });
});
