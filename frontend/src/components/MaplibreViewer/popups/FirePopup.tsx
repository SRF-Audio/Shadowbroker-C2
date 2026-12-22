'use client';

import React from 'react';
import { HudAwarePopup as Popup } from '@/components/map/HudAwarePopup';

export interface FireView {
  lat: number;
  lng: number;
  frp: number;
  brightness: number;
  confidence: string;
  daynight: string;
  acqDate: string;
  acqTime: string;
}

export interface FirePopupProps {
  fire: FireView;
  onClose: () => void;
}

export function formatAcquisitionTime(date: string, time: string): string {
  const digits = (time || '').replace(/\D/g, '').padStart(4, '0').slice(-4);
  const clock = time ? `${digits.slice(0, 2)}:${digits.slice(2)} UTC` : '';
  return [date, clock].filter(Boolean).join(' ') || 'UNKNOWN';
}

export function fireIntensity(frp: number): string {
  if (!Number.isFinite(frp) || frp <= 0) return 'UNKNOWN';
  if (frp >= 100) return 'EXTREME';
  if (frp >= 20) return 'HIGH';
  if (frp >= 5) return 'MODERATE';
  return 'LOW';
}

export function FirePopup({ fire, onClose }: FirePopupProps) {
  return (
    <Popup
      longitude={fire.lng}
      latitude={fire.lat}
      closeButton={false}
      closeOnClick={false}
      onClose={onClose}
      anchor="bottom"
      offset={12}
      maxWidth="280px"
    >
      <div className="map-popup border border-orange-500/40 min-w-[200px]">
        <div className="map-popup-title text-orange-400 border-b border-orange-500/20 pb-1">
          THERMAL HOTSPOT
        </div>
        <div className="map-popup-row text-[#8899aa]">
          INTENSITY: <span className="text-white">{fireIntensity(fire.frp)}</span>
        </div>
        <div className="map-popup-row text-[#8899aa]">
          FIRE POWER: <span className="text-white">{fire.frp.toFixed(1)} MW</span>
        </div>
        <div className="map-popup-row text-[#8899aa]">
          BRIGHTNESS: <span className="text-white">{fire.brightness.toFixed(1)} K</span>
        </div>
        <div className="map-popup-row text-[#8899aa]">
          CONFIDENCE: <span className="text-white">{fire.confidence || 'UNKNOWN'}</span>
        </div>
        <div className="map-popup-row text-[#8899aa]">
          PASS: <span className="text-white">{fire.daynight || 'UNKNOWN'}</span>
        </div>
        <div className="map-popup-row text-[#8899aa]">
          DETECTED:{' '}
          <span className="text-white">{formatAcquisitionTime(fire.acqDate, fire.acqTime)}</span>
        </div>
        <div className="mt-1.5 text-[10px] text-orange-600 tracking-wider">SOURCE: NASA FIRMS</div>
      </div>
    </Popup>
  );
}
