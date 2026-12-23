'use client';

import React from 'react';
import { HudAwarePopup as Popup } from '@/components/map/HudAwarePopup';

export interface PskSpotView {
  sender: string;
  receiver: string;
  frequency: number;
  mode: string;
  snr: number;
  time: string;
  lat: number;
  lon: number;
}

export interface PskSpotPopupProps {
  spot: PskSpotView;
  onClose: () => void;
}

export function formatPskFrequency(hz: number): string {
  if (!Number.isFinite(hz) || hz <= 0) return 'UNKNOWN';
  return `${(hz / 1_000_000).toFixed(3)} MHz`;
}

export function formatPskSnr(snr: number): string {
  if (!Number.isFinite(snr)) return 'UNKNOWN';
  return `${snr > 0 ? '+' : ''}${snr} dB`;
}

export function PskSpotPopup({ spot, onClose }: PskSpotPopupProps) {
  return (
    <Popup
      longitude={spot.lon}
      latitude={spot.lat}
      closeButton={false}
      closeOnClick={false}
      onClose={onClose}
      anchor="bottom"
      offset={12}
      maxWidth="280px"
    >
      <div className="map-popup border border-green-500/40 min-w-[200px]">
        <div className="map-popup-title text-green-400 border-b border-green-500/20 pb-1">
          PSK REPORTER SPOT
        </div>
        <div className="map-popup-row text-[#8899aa]">
          SENDER: <span className="text-white">{spot.sender || 'UNKNOWN'}</span>
        </div>
        <div className="map-popup-row text-[#8899aa]">
          RECEIVER: <span className="text-white">{spot.receiver || 'UNKNOWN'}</span>
        </div>
        <div className="map-popup-row text-[#8899aa]">
          FREQUENCY: <span className="text-white">{formatPskFrequency(spot.frequency)}</span>
        </div>
        <div className="map-popup-row text-[#8899aa]">
          MODE: <span className="text-white">{spot.mode || 'UNKNOWN'}</span>
        </div>
        <div className="map-popup-row text-[#8899aa]">
          SNR: <span className="text-white">{formatPskSnr(spot.snr)}</span>
        </div>
        {spot.time && (
          <div className="map-popup-row text-[#8899aa]">
            TIME: <span className="text-white">{spot.time}</span>
          </div>
        )}
        <div className="mt-1.5 text-[10px] text-green-600 tracking-wider">
          SOURCE: PSKREPORTER.INFO
        </div>
      </div>
    </Popup>
  );
}
