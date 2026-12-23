'use client';

import { useEffect, useRef } from 'react';

type HlsLike = { destroy(): void };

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
    let hls: HlsLike | null = null;
    let cancelled = false;
    const fail = () => {
      if (!cancelled) failRef.current();
    };
    const onError = () => fail();
    el.addEventListener('error', onError);
    let started = false;
    let recovering = false;
    const onPlaying = () => {
      started = true;
    };
    el.addEventListener('playing', onPlaying);
    (async () => {
      const looksHls = isHls || /\.m3u8($|\?)/i.test(url);
      const Hls = looksHls ? (await import('hls.js')).default : null;
      if (cancelled) return;
      if (Hls && Hls.isSupported()) {
        const inst = new Hls({ enableWorker: true, enableCEA708Captions: false, enableWebVTT: false, renderTextTracksNatively: false });
        inst.on(Hls.Events.ERROR, (_e: unknown, data: { fatal?: boolean; type?: string }) => {
          if (!data.fatal) return;
          if (started && !recovering) {
            recovering = true;
            if (data.type === Hls.ErrorTypes.MEDIA_ERROR) inst.recoverMediaError();
            else inst.startLoad();
            window.setTimeout(() => {
              recovering = false;
            }, 30_000);
            return;
          }
          fail();
        });
        inst.loadSource(url);
        inst.attachMedia(el as HTMLVideoElement);
        hls = inst;
      } else if (looksHls && !el.canPlayType('application/vnd.apple.mpegurl')) {
        return fail();
      } else {
        el.src = url;
      }
      el.play().catch((err: unknown) => {
        if (!cancelled && (err as { name?: string })?.name === 'NotAllowedError') blockedRef.current?.();
      });
    })();
    return () => {
      cancelled = true;
      el.removeEventListener('error', onError);
      el.removeEventListener('playing', onPlaying);
      hls?.destroy();
      el.removeAttribute('src');
      el.load();
    };
  }, [ref, url, isHls]);
}
