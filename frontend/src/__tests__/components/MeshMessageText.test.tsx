import React from 'react';
import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it } from 'vitest';

import { MeshMessageText } from '@/components/MeshChat/MeshMessageText';

const BASE64_BLOB =
  'DTwFAAASDwhlHSIiwkAlVjTSPSi8CgQ29weSwgZGlyZWN0IGNvbm5lY3Rpb24DQAAWhcVAAAaDRimBCXAXMFqKAG4AQ';

describe('MeshMessageText', () => {
  afterEach(cleanup);

  it('lets an unbroken payload shrink and wrap instead of widening its flex row', () => {
    render(
      <div className="flex">
        <MeshMessageText text={BASE64_BLOB} />
      </div>,
    );
    const node = screen.getByText(BASE64_BLOB);
    expect(node.className).toContain('min-w-0');
    expect(node.className).toContain('[overflow-wrap:anywhere]');
    expect(node.className).not.toContain('break-words');
  });

  it('keeps the per-row colour class', () => {
    render(<MeshMessageText text="hello" className="text-cyan-300" />);
    expect(screen.getByText('hello').className).toContain('text-cyan-300');
  });
});
