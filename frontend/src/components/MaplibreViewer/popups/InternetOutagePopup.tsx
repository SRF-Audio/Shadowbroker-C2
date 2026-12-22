'use client';

import React from 'react';
import { HudAwarePopup as Popup } from '@/components/map/HudAwarePopup';
import type { InternetOutage } from '@/types/dashboard';

export interface InternetOutagePopupProps {
  outage: InternetOutage;
  onClose: () => void;
}

export function InternetOutagePopup({ outage, onClose }: InternetOutagePopupProps) {
  const where = outage.region_name || outage.region_code;
  return (
    <Popup
      longitude={outage.lng}
      latitude={outage.lat}
      closeButton={false}
      closeOnClick={false}
      onClose={onClose}
      anchor="bottom"
      offset={12}
      maxWidth="300px"
    >
      <div className="map-popup border border-slate-400/40 min-w-[220px]">
        <div className="map-popup-title text-slate-300 border-b border-slate-400/20 pb-1">
          INTERNET OUTAGE
        </div>
        <div className="map-popup-row text-[#8899aa]">
          AREA: <span className="text-white">{where}</span>
        </div>
        {outage.country_name && (
          <div className="map-popup-row text-[#8899aa]">
            COUNTRY: <span className="text-white">{outage.country_name}</span>
          </div>
        )}
        <div className="map-popup-row text-[#8899aa]">
          LEVEL: <span className="text-white">{(outage.level || 'unknown').toUpperCase()}</span>
        </div>
        <div className="map-popup-row text-[#8899aa]">
          {outage.measure_label}: <span className="text-white">{outage.measure_value}</span>
        </div>
        <div className="map-popup-row text-[#8899aa]">
          SOURCE: <span className="text-white">{outage.source_label}</span>
        </div>
        <div className="mt-1.5 text-[10px] leading-snug text-[#8899aa]">{outage.severity_note}</div>
      </div>
    </Popup>
  );
}
