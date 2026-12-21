import React from 'react';
import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it } from 'vitest';

import { BodyPortal } from '@/components/MeshChat/BodyPortal';

afterEach(cleanup);

describe('BodyPortal', () => {
  it('renders outside the stacking context of the panel that mounts it', () => {
    const { container } = render(
      <div data-testid="column" style={{ position: 'relative', zIndex: 1 }}>
        <BodyPortal>
          <div>sender popup</div>
        </BodyPortal>
      </div>,
    );
    const popup = screen.getByText('sender popup');
    expect(container.contains(popup)).toBe(false);
    expect(popup.parentElement).toBe(document.body);
  });
});
