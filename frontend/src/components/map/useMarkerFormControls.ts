import { useEffect, useState } from 'react';

export function useMarkerFormControls<T extends HTMLElement = HTMLDivElement>() {
  const [element, setElement] = useState<T | null>(null);

  useEffect(() => {
    if (!element) return;
    const onMouseDown = (e: MouseEvent) => {
      e.stopPropagation();
    };
    const onWheel = (e: WheelEvent) => {
      e.stopPropagation();
    };
    element.addEventListener('mousedown', onMouseDown);
    element.addEventListener('wheel', onWheel);
    return () => {
      element.removeEventListener('mousedown', onMouseDown);
      element.removeEventListener('wheel', onWheel);
    };
  }, [element]);

  return setElement;
}
