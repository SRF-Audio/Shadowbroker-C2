import { VIEWER_BASE_PATH, VIEWER_DATA_BASE } from '@/viewer/config';
import type { RadioStation } from '@/types/dashboard';

const hour = () => Math.floor(Date.now() / 3_600_000);

export const tvGuideUrl = () => `${VIEWER_DATA_BASE}/broadcast/tv.json?v=${hour()}`;
export const radioCountriesUrl = () => `${VIEWER_DATA_BASE}/broadcast/radio/countries.json?v=${hour()}`;
export const radioStationsUrl = (countryCode: string) =>
  `${VIEWER_DATA_BASE}/broadcast/radio/${encodeURIComponent(countryCode)}.json?v=${hour()}`;

export async function fetchList(url: string): Promise<Response> {
  try {
    const res = await fetch(url);
    if (res.ok) return res;
  } catch {
  }
  return fetch(url.replace(VIEWER_DATA_BASE, VIEWER_BASE_PATH));
}

export async function loadRadioMap(): Promise<RadioStation[]> {
  const res = await fetchList(`${VIEWER_DATA_BASE}/broadcast/radio/map.json?v=${hour()}`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as { stations?: RadioStation[] }).stations ?? [];
}
