import { useCallback, useEffect, useRef, type RefObject } from 'react';

const BOTTOM_TOLERANCE_PX = 40;

export function useStickToBottom(
  endRef: RefObject<HTMLElement | null>,
  viewKey: string,
  contentToken: unknown,
  onBottomChange?: (atBottom: boolean) => void,
) {
  const stickToBottomRef = useRef(true);

  const findScroller = useCallback(() => {
    let container = endRef.current?.parentElement ?? null;
    while (container) {
      const overflow = getComputedStyle(container).overflowY;
      if (overflow === 'auto' || overflow === 'scroll') return container;
      container = container.parentElement;
    }
    return null;
  }, [endRef]);

  useEffect(() => {
    const container = findScroller();
    if (!container) return;
    const onScroll = () => {
      stickToBottomRef.current =
        container.scrollHeight - container.scrollTop - container.clientHeight < BOTTOM_TOLERANCE_PX;
      onBottomChange?.(stickToBottomRef.current);
    };
    container.addEventListener('scroll', onScroll);
    return () => container.removeEventListener('scroll', onScroll);
  }, [findScroller, viewKey, onBottomChange]);

  useEffect(() => {
    stickToBottomRef.current = true;
  }, [viewKey]);

  useEffect(() => {
    if (!stickToBottomRef.current) return;
    const container = findScroller();
    if (container) container.scrollTop = container.scrollHeight;
  }, [findScroller, viewKey, contentToken]);

  const scrollToBottom = useCallback(() => {
    stickToBottomRef.current = true;
    const container = findScroller();
    if (container) container.scrollTop = container.scrollHeight;
  }, [findScroller]);

  return { stickToBottomRef, scrollToBottom };
}
