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
});
