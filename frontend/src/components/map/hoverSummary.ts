export const HOVER_ROW_CAP = 8;

export type HoverFeature = {
  layer?: { id?: string };
  properties?: Record<string, unknown> | null;
};

export type HoverRow = { key: string; type: string; id: string; clusterCount?: number };

export type HoverSummary = { rows: HoverRow[]; more: number };

function asText(value: unknown): string {
  return value === undefined || value === null ? '' : String(value);
}

export function summarizeHover(
  features: readonly HoverFeature[] | null | undefined,
  cap: number = HOVER_ROW_CAP,
): HoverSummary | null {
  const rows: HoverRow[] = [];
  const seen = new Set<string>();
  for (const feature of features ?? []) {
    const props = feature.properties ?? {};
    const layerId = feature.layer?.id ?? '';
    const isCluster = Boolean(props.cluster);
    const type = isCluster ? 'cluster' : asText(props.type);
    const id = isCluster ? '' : asText(props.id);
    const key = `${layerId}|${type}|${id}|${isCluster ? asText(props.cluster_id) : ''}`;
    if (seen.has(key)) continue;
    seen.add(key);
    const count = Number(props.point_count);
    rows.push({
      key,
      type,
      id,
      clusterCount: isCluster && Number.isFinite(count) ? count : undefined,
    });
  }
  const shown = rows.filter((row) => hoverRowText(row) !== '');
  if (shown.length === 0) return null;
  return { rows: shown.slice(0, cap), more: Math.max(0, shown.length - cap) };
}

export function withModelHit(
  features: readonly HoverFeature[] | null | undefined,
  modelProps: Record<string, unknown> | null | undefined,
): readonly HoverFeature[] {
  const base = features ?? [];
  if (!modelProps) return base;
  return [{ layer: { id: 'altitude-models' }, properties: modelProps }, ...base];
}

export function hoverRowText(row: HoverRow): string {
  if (row.clusterCount !== undefined) return `${row.clusterCount} items, click to zoom`;
  if (!row.type && !row.id) return '';
  return row.id ? `${row.type} ${row.id}`.trim() : row.type;
}
