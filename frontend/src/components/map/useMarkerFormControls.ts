import { useEffect, useState } from 'react';

export function useMarkerFormControls<T extends HTMLElement = HTMLDivElement>() {
  const [element, setElement] = useState<T | null>(null);

  useEffect(() => {
    if (!element) return;
    const onMouseDown = (e: MouseEvent) => {
      e.stopPropagation();
    };
    element.addEventListener('mousedown', onMouseDown);
    return () => element.removeEventListener('mousedown', onMouseDown);
  }, [element]);

  return setElement;
}
