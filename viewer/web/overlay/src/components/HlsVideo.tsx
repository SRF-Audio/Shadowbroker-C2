'use client';

import { useCallback, useImperativeHandle, useRef, forwardRef } from 'react';
import { useMediaSource } from '@/hooks/useMediaSource';

export interface HlsVideoHandle {
  play(): void;
  pause(): void;
  get paused(): boolean;
}

const HlsVideo = forwardRef<
  HlsVideoHandle,
  { url: string; className?: string; onError?: () => void; onLoaded?: () => void }
>(({ url, className, onError, onLoaded }, ref) => {
  const videoRef = useRef<HTMLVideoElement>(null);
  const pausedRef = useRef(false);
  const errorRef = useRef(onError);
  errorRef.current = onError;
  const fail = useCallback(() => errorRef.current?.(), []);

  useMediaSource(videoRef, url || null, true, fail);

  useImperativeHandle(ref, () => ({
    play: () => {
      pausedRef.current = false;
      void videoRef.current?.play();
    },
    pause: () => {
      pausedRef.current = true;
      videoRef.current?.pause();
    },
    get paused() {
      return pausedRef.current;
    },
  }));

  return (
    <div className="relative w-full h-full">
      <video
        ref={videoRef}
        autoPlay
        muted
        playsInline
        aria-label="Camera stream"
        onPlaying={() => onLoaded?.()}
        className={className}
      />
    </div>
  );
});

HlsVideo.displayName = 'HlsVideo';
export default HlsVideo;
