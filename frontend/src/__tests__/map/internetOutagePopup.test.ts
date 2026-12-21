import { describe, expect, it } from 'vitest';
import { describeOutage } from '@/components/MaplibreViewer/popups/InternetOutagePopup';
import { buildInternetOutagesGeoJSON } from '@/components/map/geoJSONBuilders';
import type { InternetOutage } from '@/types/dashboard';

const atlas: InternetOutage = {
  region_code: 'RIPE-NL',
  region_name: 'NL (Atlas probes)',
  country_code: 'NL',
  country_name: 'NL',
  level: 'critical',
  datasource: 'ripe-atlas',
  severity: 54,
  lat: 52.1,
  lng: 5.1,
  probe_count: 22,
};

const ioda: InternetOutage = {
  region_code: 'R1',
  region_name: 'Tehran',
  country_code: 'IR',
  country_name: 'Iran',
  level: 'critical',
  datasource: 'bgp',
  severity: 70,
  lat: 35.7,
  lng: 51.4,
};

describe('describeOutage', () => {
  it('reports probe count and says the Atlas score is derived', () => {
    const d = describeOutage(atlas);
    expect(d.sourceLabel).toBe('RIPE Atlas');
    expect(d.measureLabel).toBe('DISCONNECTED PROBES');
    expect(d.measureValue).toBe('22');
    expect(d.meaning).toContain('derived, not measured');
  });

  it('reports a measured drop for IODA entries', () => {
    const d = describeOutage(ioda);
    expect(d.sourceLabel).toBe('IODA (bgp)');
    expect(d.measureValue).toBe('70%');
    expect(d.meaning).toContain('Measured drop');
  });
});

describe('buildInternetOutagesGeoJSON', () => {
  it('does not call an Atlas score a percent drop', () => {
    const fc = buildInternetOutagesGeoJSON([atlas, ioda]);
    const [a, i] = fc!.features;
    expect(a.properties!.detail).toContain('22 probes disconnected');
    expect(a.properties!.detail).not.toContain('% drop');
    expect(i.properties!.detail).toContain('70% drop');
  });
});
