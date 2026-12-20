import * as fs from 'node:fs';
import * as path from 'node:path';
import { fileURLToPath } from 'node:url';

import { describe, expect, it } from 'vitest';

import { draftInputState } from '@/components/MeshChat/utils';

describe('Meshtastic draft input stays editable', () => {
  it('never disables the textarea on the meshtastic tab when the lane is blocked', () => {
    expect(draftInputState('meshtastic', false, true)).toEqual({ disabled: false, readOnly: false });
  });

  it('makes the textarea read only only while a send is in flight', () => {
    expect(draftInputState('meshtastic', true, true)).toEqual({ disabled: false, readOnly: true });
  });

  it('keeps other tabs disabled when their input is disabled', () => {
    expect(draftInputState('infonet', false, true)).toEqual({ disabled: true, readOnly: false });
    expect(draftInputState('dms', false, false)).toEqual({ disabled: false, readOnly: false });
  });

  it('refuses to send over meshtastic while wormhole is active and keeps the draft', () => {
    const here = path.dirname(fileURLToPath(import.meta.url));
    const source = fs.readFileSync(
      path.resolve(here, '../../components/MeshChat/useMeshChatController.ts'),
      'utf-8',
    );
    const start = source.indexOf('const handleSend = async () => {');
    const body = source.slice(start, source.indexOf('setInputValue(\'\');', start));
    expect(body).toMatch(/activeTab === 'meshtastic' && publicMeshBlockedByWormhole/);
  });
});
