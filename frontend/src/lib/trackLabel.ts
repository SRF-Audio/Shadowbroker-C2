export type LabelledEntity = { id: string | number; type: string; name?: string | null };

const LABEL_FIELDS = ['callsign', 'name', 'title', 'label', 'place', 'registration'] as const;

function text(value: unknown): string {
  return typeof value === 'string' || typeof value === 'number' ? String(value).trim() : '';
}

export function trackLabel(
  entity: LabelledEntity | null | undefined,
  track: object | null | undefined,
): string {
  if (!entity) return '';
  const fields = (track ?? {}) as Record<string, unknown>;
  const callsign = text(fields.callsign);
  if (callsign) return callsign;
  const named = text(entity.name);
  if (named) return named;
  for (const field of LABEL_FIELDS) {
    const value = text(fields[field]);
    if (value) return value;
  }
  return `${entity.type} ${entity.id}`;
}
