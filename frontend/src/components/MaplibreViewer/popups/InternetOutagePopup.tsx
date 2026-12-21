'use client';

import React from 'react';
import { HudAwarePopup as Popup } from '@/components/map/HudAwarePopup';
import type { InternetOutage } from '@/types/dashboard';

export interface InternetOutagePopupProps {
  outage: InternetOutage;
  onClose: () => void;
}

export interface OutageDescription {
  sourceLabel: string;
  measureLabel: string;
  measureValue: string;
  meaning: string;
}

export function describeOutage(outage: InternetOutage): OutageDescription {
  if (outage.datasource === 'ripe-atlas') {
    const probes = outage.probe_count ?? 0;
    return {
      sourceLabel: 'RIPE Atlas',
      measureLabel: 'DISCONNECTED PROBES',
      measureValue: String(probes),
      meaning: `Score ${outage.severity}% is derived, not measured: 10 + 2 per disconnected probe, capped at 80. It marks the centroid of the disconnected probes in a country that IODA does not report.`,
    };
  }
  return {
    sourceLabel: `IODA (${outage.datasource || 'unknown'})`,
    measureLabel: 'DROP VS HISTORY',
    measureValue: `${outage.severity}%`,
    meaning:
      'Measured drop in signal compared with this region’s own recent history. Higher means a larger share of the network went dark.',
  };
}

export function InternetOutagePopup({ outage, onClose }: InternetOutagePopupProps) {
  const info = describeOutage(outage);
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
          {info.measureLabel}: <span className="text-white">{info.measureValue}</span>
        </div>
        <div className="map-popup-row text-[#8899aa]">
          SOURCE: <span className="text-white">{info.sourceLabel}</span>
        </div>
        <div className="mt-1.5 text-[10px] leading-snug text-[#8899aa]">{info.meaning}</div>
      </div>
    </Popup>
  );
}
