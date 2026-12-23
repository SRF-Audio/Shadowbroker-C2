const MAX_FUTURE_MS = 5_000;

export function trackAgeSeconds(
  positionTime: number | null | undefined,
  nowMs: number,
  fallbackSeconds: number,
  maxAgeMs = Infinity,
): number {
  const posMs = typeof positionTime === 'number' ? positionTime * 1000 : NaN;
  if (!Number.isFinite(posMs) || posMs > nowMs + MAX_FUTURE_MS) return fallbackSeconds;
  if (nowMs - posMs > maxAgeMs) return fallbackSeconds;
  return Math.max(0, (nowMs - posMs) / 1000);
}
