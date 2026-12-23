import { describe, expect, it } from 'vitest';
import {
  formatPskFrequency,
  formatPskSnr,
} from '@/components/MaplibreViewer/popups/PskSpotPopup';

describe('formatPskFrequency', () => {
  it('converts hertz to megahertz with three decimals', () => {
    expect(formatPskFrequency(14074000)).toBe('14.074 MHz');
  });

  it('reports unknown for missing or invalid values', () => {
    expect(formatPskFrequency(0)).toBe('UNKNOWN');
    expect(formatPskFrequency(Number.NaN)).toBe('UNKNOWN');
  });
});

describe('formatPskSnr', () => {
  it('signs positive values and keeps negatives', () => {
    expect(formatPskSnr(5)).toBe('+5 dB');
    expect(formatPskSnr(-12)).toBe('-12 dB');
    expect(formatPskSnr(0)).toBe('0 dB');
  });

  it('reports unknown for invalid values', () => {
    expect(formatPskSnr(Number.NaN)).toBe('UNKNOWN');
  });
});
