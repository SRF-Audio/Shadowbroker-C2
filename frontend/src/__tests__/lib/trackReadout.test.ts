import { describe, expect, it } from 'vitest';

import { buildPredictiveGeoJSON } from '@/components/map/geoJSONBuilders';
import {
  buildTrackReadout,
  formatFlightLevel,
  formatHeading,
  formatVectorTip,
} from '@/lib/trackReadout';

describe('track readout formatting', () => {
  it('pads headings to three digits and maps north to 360', () => {
    expect(formatHeading(7)).toBe('007');
    expect(formatHeading(0)).toBe('360');
    expect(formatHeading(359.6)).toBe('360');
    expect(formatHeading(-90)).toBe('270');
    expect(formatHeading(null)).toBe('---');
  });

  it('shows altitude as a three digit flight level', () => {
    expect(formatFlightLevel(10668)).toBe('350');
    expect(formatFlightLevel(914.4)).toBe('030');
    expect(formatFlightLevel(0)).toBe('000');
    expect(formatFlightLevel(null)).toBe('---');
  });

  it('labels the vector tip with minutes and distance in the chosen unit', () => {
    expect(formatVectorTip(37.5, 5, 'imperial')).toBe('5 min · 43.2 mi');
    expect(formatVectorTip(37.5, 5, 'metric')).toBe('5 min · 69.5 km');
    expect(formatVectorTip(120, 5, 'metric')).toBe('5 min · 222 km');
  });
});

describe('buildTrackReadout', () => {
  const coords: [number, number] = [4.5, 52.1];

  it('keeps a true track of zero instead of falling through', () => {
    const r = buildTrackReadout({ true_track: 0, heading: 90, speed_knots: 100 }, coords, true);
    expect(r?.heading).toBe(0);
  });

  it('omits altitude for tracks without one', () => {
    const r = buildTrackReadout({ cog: 120, sog: 14, alt: 50 }, coords, false);
    expect(r).toMatchObject({ heading: 120, speedKnots: 14, altitudeMeters: null });
  });

  it('returns nothing without a position or any data', () => {
    expect(buildTrackReadout({ heading: 10 }, null, true)).toBeNull();
    expect(buildTrackReadout({}, coords, true)).toBeNull();
  });
});

describe('predictive vector endpoint', () => {
  it('carries the minutes and distance the vector represents', () => {
    const fc = buildPredictiveGeoJSON({ lat: 52, lng: 4, true_track: 90, speed_knots: 450, alt: 10000 });
    const endpoint = fc?.features.find((f) => f.properties?.type === 'predictive-endpoint');
    expect(endpoint?.properties?.minutes).toBe(5);
    expect(endpoint?.properties?.distance_nm).toBeCloseTo(37.5, 5);
  });
});
