export function entityFromAltitudePick(props: Record<string, unknown>) {
  const pickProps = props as Record<string, string | number | undefined>;
  return {
    id: pickProps.id as string | number,
    type: String(pickProps.type ?? ''),
    name: pickProps.name as string | undefined,
    media_url: pickProps.media_url as string | undefined,
    extra: pickProps,
  };
}
