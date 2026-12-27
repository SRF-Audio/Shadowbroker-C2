import { useCallback } from 'react';
import { bullseyeBearingRange, type BullseyeAnchor } from '@/lib/bullseye';
import { useMagneticDeclination } from '@/hooks/useMagneticDeclination';
import { useBearingReference } from '@/lib/bearingReference';
import { useUnitSystem } from '@/lib/unitSystem';

export function useBullseyeFormatter(anchor: BullseyeAnchor | null) {
  const [unit] = useUnitSystem();
  const [reference] = useBearingReference();
  const { declinationDeg } = useMagneticDeclination(
    anchor ? [anchor.lng, anchor.lat] : null,
    reference === 'magnetic',
  );
  return useCallback(
    (target: [number, number]) =>
      anchor ? bullseyeBearingRange(anchor, target, unit, reference, declinationDeg) : null,
    [anchor, unit, reference, declinationDeg],
  );
}
