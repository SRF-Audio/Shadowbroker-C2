export function isGrounded(
  altM: number | null | undefined,
  speedKt: number | null | undefined,
  heli: boolean,
): boolean {
  const known = typeof speedKt === 'number' && Number.isFinite(speedKt);
  const slow = known && speedKt < 40;
  if (altM != null && Number.isFinite(altM) && altM <= 100) return slow || !known;
  return !heli && slow;
}
