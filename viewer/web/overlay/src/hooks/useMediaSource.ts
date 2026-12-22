'use client';

import { useEffect, useRef } from 'react';
import { VIEWER_BASE_PATH } from '@/viewer/config';

export function useMediaSource(
  ref: React.RefObject<HTMLMediaElement | null>,
  url: string | null,
  isHls: boolean,
  onFail: () => void,
  onBlocked?: () => void,
) {
  const failRef = useRef(onFail);
  failRef.current = onFail;
  const blockedRef = useRef(onBlocked);
  blockedRef.current = onBlocked;

  useEffect(() => {
    const el = ref.current;
    if (!el || !url) return;
    let cancelled = false;

    if (!isHls && !/\.m3u8($|\?)/i.test(url)) {
      const onError = () => {
        if (!cancelled) failRef.current();
      };
      el.addEventListener('error', onError);
      el.src = url;
      el.play().catch((err: unknown) => {
        if (!cancelled && (err as { name?: string })?.name === 'NotAllowedError') blockedRef.current?.();
      });
      return () => {
        cancelled = true;
        el.removeEventListener('error', onError);
        el.removeAttribute('src');
        el.load();
      };
    }
    if (el.tagName !== 'VIDEO') {
      failRef.current();
      return;
    }

    const frame = document.createElement('iframe');
    frame.setAttribute('sandbox', 'allow-scripts');
    frame.allow = 'autoplay; fullscreen; picture-in-picture';
    frame.referrerPolicy = 'no-referrer';
    frame.title = el.getAttribute('aria-label') || 'Live TV';
    frame.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;border:0;background:#000';
    frame.src = `${VIEWER_BASE_PATH}/tv-player.html`;
    const send = (message: Record<string, unknown>) => frame.contentWindow?.postMessage(message, '*');
    const onMessage = (e: MessageEvent) => {
      if (cancelled || e.source !== frame.contentWindow) return;
      const what = (e.data as { tv?: unknown } | null)?.tv;
      if (what === 'ready') send({ tv: 'load', url, muted: el.muted });
      else if (what === 'playing' || what === 'waiting') el.dispatchEvent(new Event(what));
      else if (what === 'blocked') blockedRef.current?.();
      else if (what === 'failed') failRef.current();
    };
    const onVolume = () => send({ tv: 'mute', muted: el.muted });
    window.addEventListener('message', onMessage);
    el.addEventListener('volumechange', onVolume);
    el.play = () => {
      send({ tv: 'play' });
      return Promise.resolve();
    };
    el.pause = () => send({ tv: 'pause' });
    el.insertAdjacentElement('afterend', frame);
    return () => {
      cancelled = true;
      window.removeEventListener('message', onMessage);
      el.removeEventListener('volumechange', onVolume);
      delete (el as { play?: unknown }).play;
      delete (el as { pause?: unknown }).pause;
      frame.remove();
    };
  }, [ref, url, isHls]);
}
