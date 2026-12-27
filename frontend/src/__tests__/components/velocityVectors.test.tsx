import React from 'react';
import { cleanup, render } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';

const layers: string[] = [];

vi.mock('react-map-gl/maplibre', () => ({
  Source: ({ id, children }: { id: string; children: React.ReactNode }) => (
    <div data-source={id}>{children}</div>
  ),
  Layer: ({ id }: { id: string }) => {
    layers.push(id);
    return null;
  },
}));

import VelocityVectors from '@/components/map/VelocityVectors';
import { buildVelocityVector } from '@/lib/velocityVector';

afterEach(() => {
  cleanup();
  layers.length = 0;
});

const moving = buildVelocityVector({ position: [4, 52], speedKnots: 300, headingDeg: 45 }, 2);

describe('VelocityVectors', () => {
  it('draws a vector for the primary and the secondary track', () => {
    render(<VelocityVectors primary={moving} secondary={moving} primaryColor="#0f0" secondaryColor="#f0f" />);
    expect(layers).toEqual([
      'velocity-primary-line-glow',
      'velocity-primary-line-layer',
      'velocity-primary-tip-layer',
      'velocity-secondary-line-glow',
      'velocity-secondary-line-layer',
      'velocity-secondary-tip-layer',
    ]);
  });

  it('draws only what exists', () => {
    render(<VelocityVectors primary={moving} secondary={null} primaryColor="#0f0" secondaryColor="#f0f" />);
    expect(layers).toEqual(['velocity-primary-line-glow',
      'velocity-primary-line-layer', 'velocity-primary-tip-layer']);
  });
});
