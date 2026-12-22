import { describe, expect, it } from 'vitest';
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
  source_label: 'RIPE Atlas',
  measure_label: 'DISCONNECTED PROBES',
  measure_value: '22',
  severity_note: 'Score 54% is derived, not measured.',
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
  source_label: 'IODA (bgp)',
  measure_label: 'DROP VS HISTORY',
  measure_value: '70%',
  severity_note: 'Measured drop in signal.',
};

describe('buildInternetOutagesGeoJSON', () => {
  it('does not call an Atlas score a percent drop', () => {
    const fc = buildInternetOutagesGeoJSON([atlas, ioda]);
    const [a, i] = fc!.features;
    expect(a.properties!.detail).toContain('22 probes disconnected');
    expect(a.properties!.detail).not.toContain('% drop');
    expect(i.properties!.detail).toContain('70% drop');
  });
});
