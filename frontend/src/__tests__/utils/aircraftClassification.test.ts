import { describe, it, expect } from 'vitest';
import { classifyAircraft, BIZJET_TYPES } from '@/utils/aircraftClassification';

describe('classifyAircraft', () => {
  it('shows helicopters and tiltrotors with the helicopter icon', () => {
    expect(classifyAircraft('H60', 'helicopter')).toBe('heli');
    expect(classifyAircraft('V22', 'tiltrotor')).toBe('heli');
  });

  it('shows turboprops and piston aircraft with the propeller icon', () => {
    expect(classifyAircraft('AT72', 'turboprop')).toBe('turboprop');
    expect(classifyAircraft('C172', 'piston')).toBe('turboprop');
  });

  it('shows jets as airliners', () => {
    expect(classifyAircraft('B738', 'jet')).toBe('airliner');
    expect(classifyAircraft('MD90', 'jet')).toBe('airliner');
  });

  it('does not use the model code to pick a helicopter or propeller icon', () => {
    expect(classifyAircraft('H60')).toBe('airliner');
    expect(classifyAircraft('AT72')).toBe('airliner');
    expect(classifyAircraft('C172', '')).toBe('airliner');
  });

  it('keeps the business jet icon for the listed types until the backend has a source', () => {
    expect(classifyAircraft('C25A', 'jet')).toBe('bizjet');
    expect(classifyAircraft('c25a', 'jet')).toBe('bizjet');
    expect(BIZJET_TYPES.size).toBeGreaterThan(50);
  });

  it('shows a helicopter before a business jet entry', () => {
    expect(classifyAircraft('C25A', 'helicopter')).toBe('heli');
  });

  it('defaults to the airliner icon for unknown types and empty models', () => {
    expect(classifyAircraft('')).toBe('airliner');
    expect(classifyAircraft('ZZZZ', 'other')).toBe('airliner');
  });
});
