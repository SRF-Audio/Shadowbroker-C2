import { isGrounded } from '@/lib/aircraftGrounded';
import { bladeXY, box, fin, loft, slab, TINT, type MeshBuilder, type Vec3 } from '@/components/map/meshKit';
import { aircraftSilhouette, buildAircraftMesh } from '@/components/map/aircraftMeshes';
import { AIRCRAFT_MESHES, aircraftShape, isAircraftMesh, isHeliMesh, realMetres, type AircraftMesh } from '@/components/map/aircraftTypes';
import { buildSatelliteMesh, meshForSatellite, SATELLITE_MESHES, type SatelliteMesh } from '@/components/map/satelliteMeshes';
import type { CustomLayerInterface, CustomRenderMethodInput, Map as MaplibreMap } from 'maplibre-gl';
import type * as GeoJSON from 'geojson';

export const ALTITUDE_LAYER_ID = 'sb-altitude-objects';
const EARTH_RADIUS_M = 6371008.8;
const DEG = Math.PI / 180;
const MAX_ORBIT_KM = 60_000;
const ISS_NORAD = 25544;
const STATION_NORADS = new Set([ISS_NORAD, 48274]);

export type AltitudeMesh = SatelliteMesh | AircraftMesh;

const isSatellite = (mesh: AltitudeMesh): mesh is SatelliteMesh => !isAircraftMesh(mesh);

export type AltitudeObject = {
  lng: number;
  lat: number;
  altM: number;
  headingDeg: number;
  mesh: AltitudeMesh;
  color: [number, number, number];
  scale?: number;
  alpha?: number;
  speedRadS?: number;
  baseTimeMs?: number;
  travelS?: number;
  altGlide?: [number, number];
  catchUp?: [number, number, number, number, number?, number?];
  leavingUntil?: number;
  altGuessed?: boolean;
  props: Record<string, unknown>;
};

export type AltitudePick = { props: Record<string, unknown>; x: number; y: number };


function hexToRgb(hex: string): [number, number, number] | null {
  const m = /^#?([0-9a-f]{6})$/i.exec(hex.trim());
  if (!m) return null;
  const n = parseInt(m[1], 16);
  return [((n >> 16) & 255) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255];
}

const GROUNDED_GREY = '#9ca3af';
const ICON_COLOURS: [RegExp, string][] = [
  [/Potus/i, '#ffd700'],
  [/Grey|Gray/i, GROUNDED_GREY],
  [/DimCyan/i, '#0891b2'],
  [/Cyan/i, '#22d3ee'],
  [/AlertRed|Red/i, '#ff2a2a'],
  [/WhiteAlert|White/i, '#f1f5f9'],
  [/DarkBlue/i, '#3b63c4'],
  [/Blue/i, '#3b82f6'],
  [/Orange/i, '#ff8c00'],
  [/Purple/i, '#a66bd6'],
  [/Slate/i, '#94a3b8'],
  [/Amber/i, '#f59e0b'],
  [/Pink/i, '#ff1493'],
  [/Lime/i, '#32cd32'],
  [/Black/i, '#3a3a3a'],
  [/Yellow|Fighter|Tanker|Recon|svgHeli$/i, '#ffd400'],
  [/Drone/i, '#ff9800'],
];

function lighten(c: [number, number, number], k: number): [number, number, number] {
  return [c[0] + (1 - c[0]) * k, c[1] + (1 - c[1]) * k, c[2] + (1 - c[2]) * k];
}

export function colourForIcon(iconId: unknown, fallback = '#22d3ee'): [number, number, number] {
  const id = typeof iconId === 'string' ? iconId : '';
  for (const [re, hex] of ICON_COLOURS) if (re.test(id)) return hexToRgb(hex)!;
  return hexToRgb(fallback)!;
}


type FC = GeoJSON.FeatureCollection | null | undefined;

function pointOf(f: GeoJSON.Feature): [number, number] | null {
  if (f.geometry?.type !== 'Point') return null;
  const [lng, lat] = f.geometry.coordinates;
  return Number.isFinite(lng) && Number.isFinite(lat) ? [lng, lat] : null;
}

export function satelliteObjects(fc: FC, baseTimeMs?: number): AltitudeObject[] {
  const out: AltitudeObject[] = [];
  for (const f of fc?.features ?? []) {
    const p = pointOf(f);
    if (!p) continue;
    const props = (f.properties ?? {}) as Record<string, unknown>;
    const altKm = Number(props.alt_km) || 0;
    const norad = Number(props.id);
    const name = String(props.name ?? '');
    const isISS = norad === ISS_NORAD;
    const station = isISS || STATION_NORADS.has(norad) || /^(TIANHE|TIANGONG)\b/i.test(name);
    const posMs = Number(props.pos_ts) * 1000;
    const base =
      baseTimeMs != null && posMs > 0 && posMs <= Date.now() + 5_000 && Date.now() - posMs <= 600_000
        ? posMs
        : baseTimeMs;
    out.push({
      lng: p[0],
      lat: p[1],
      altM: (altKm > 0 && altKm <= MAX_ORBIT_KM ? altKm : 550) * 1000,
      headingDeg: Number(props.hdg) || 0,
      ...(baseTimeMs != null && Number(props.spd) > 0 && Number(props.spd) <= MAX_SAT_KNOTS && altKm > 0 && altKm <= MAX_ORBIT_KM
        ?
          { speedRadS: (Number(props.spd) * KNOT_MPS) / (EARTH_RADIUS_M + altKm * 1000), baseTimeMs: base }
        : {}),
      mesh: station ? 'station' : meshForSatellite(props.mission, name),
      color: isISS ? hexToRgb('#ffdd00')! : (hexToRgb(String(props.color ?? '')) ?? [0.8, 0.82, 0.86]),
      props,
    });
  }
  return out;
}

function heightFromSpeed(kt: number): number {
  return Math.min(10_000, Math.max(1_500, 1_500 + ((kt - 200) * 8_500) / 250));
}

export function plausibleAircraftAltitude(altM: number, speedKt: number): number {
  if (!(altM > 0)) return 0;
  if (altM <= 20_000) return altM;
  return altM <= 30_000 && speedKt >= 300 ? altM : 0;
}

function sameContent(a: AltitudeObject[], b: AltitudeObject[]): boolean {
  if (a.length !== b.length) return false;
  for (let i = 0; i < a.length; i++) {
    const x = a[i];
    const y = b[i];
    if (
      x.lng !== y.lng ||
      x.lat !== y.lat ||
      x.altM !== y.altM ||
      x.headingDeg !== y.headingDeg ||
      x.mesh !== y.mesh ||
      x.speedRadS !== y.speedRadS ||
      x.alpha !== y.alpha ||
      x.scale !== y.scale ||
      x.color[0] !== y.color[0] ||
      x.color[1] !== y.color[1] ||
      x.color[2] !== y.color[2] ||
      x.props?.id !== y.props?.id ||
      x.props?.type !== y.props?.type
    )
      return false;
  }
  return true;
}

export function seenAtMs(seenAt: unknown, receivedMs: number): number {
  const t = typeof seenAt === 'number' ? seenAt * 1000 : NaN;
  if (!Number.isFinite(t) || t > receivedMs + 5000 || t < receivedMs - 900_000) return receivedMs;
  return Math.min(t, receivedMs);
}

export function serverReportTime(iso: string | undefined, now: number): number {
  if (!iso) return now;
  const t = Date.parse(/[zZ]|[+-]\d\d:?\d\d$/.test(iso) ? iso : `${iso}Z`);
  return Number.isFinite(t) && t <= now && now - t <= 120_000 ? t : now;
}

export type LazyGroup = (() => AltitudeObject[]) & { built?: AltitudeObject[]; step?: () => boolean };

export function lazyGroup(
  build: () => AltitudeObject[] | Generator<void, AltitudeObject[], void>,
): LazyGroup {
  let gen: Generator<void, AltitudeObject[], void> | null = null;
  const start = (): boolean => {
    const r = build();
    if (Array.isArray(r)) {
      f.built = r;
      return true;
    }
    gen = r;
    return false;
  };
  const f: LazyGroup = () => {
    if (f.built) return f.built;
    if (!gen && start()) return f.built!;
    let r = gen!.next();
    while (!r.done) r = gen!.next();
    return (f.built = r.value);
  };
  f.step = () => {
    if (f.built) return true;
    if (!gen && start()) return true;
    const r = gen!.next();
    if (r.done) f.built = r.value;
    return !!r.done;
  };
  return f;
}

function greatCircleM(lng1: number, lat1: number, lng2: number, lat2: number): number {
  const dLat = (lat2 - lat1) * DEG;
  const dLng = (lng2 - lng1) * DEG;
  const a = Math.sin(dLat / 2) ** 2 + Math.cos(lat1 * DEG) * Math.cos(lat2 * DEG) * Math.sin(dLng / 2) ** 2;
  return 2 * EARTH_RADIUS_M * Math.asin(Math.min(1, Math.sqrt(a)));
}

function positionAt(o: AltitudeObject, t: number): [number, number] {
  if (!o.speedRadS || o.baseTimeMs == null) return [o.lng, o.lat];
  const d = (o.speedRadS * (t - o.baseTimeMs)) / 1000 / DEG;
  const h = o.headingDeg * DEG;
  const lat = o.lat + d * Math.cos(h);
  return [o.lng + (d * Math.sin(h)) / Math.max(0.05, Math.cos(((o.lat + lat) / 2) * DEG)), lat];
}

export function dropGhosts(objs: AltitudeObject[]): AltitudeObject[] {
  const seen = new Map<string, AltitudeObject[]>();
  let dropped = false;
  const same = (p: AltitudeObject, o: AltitudeObject) => {
    const dtS = Math.abs((p.baseTimeMs ?? 0) - (o.baseTimeMs ?? 0)) / 1000;
    if (Math.abs(p.altM - o.altM) >= Math.min(4000, 150 + 20 * Math.min(dtS, 300))) return false;
    const t = Math.max(p.baseTimeMs ?? 0, o.baseTimeMs ?? 0);
    const [plng, plat] = positionAt(p, t);
    const [olng, olat] = positionAt(o, t);
    const turn = Math.abs(((p.headingDeg - o.headingDeg + 540) % 360) - 180) * DEG;
    const flownM = (Math.max(p.speedRadS ?? 0, o.speedRadS ?? 0) * EARTH_RADIUS_M * dtS) || 0;
    const extraDeg = Math.min(10_000, flownM * 2 * Math.sin(turn / 2)) / 111_200;
    const cosLat = Math.max(0.2, Math.cos(plat * DEG));
    return Math.abs(plat - olat) < 0.02 + extraDeg && Math.abs(plng - olng) < 0.03 + extraDeg / cosLat;
  };
  const out = objs.filter((o) => {
    const cs = String(o.props.callsign ?? '').trim();
    if (!cs) return true;
    const list = seen.get(cs);
    if (list?.some((p) => same(p, o))) {
      dropped = true;
      return false;
    }
    if (list) list.push(o);
    else seen.set(cs, [o]);
    return true;
  });
  return dropped ? out : objs;
}

export function collectionFingerprint(fc: FC): string {
  const feats = fc?.features ?? [];
  let a = 0;
  let b = 0;
  for (let i = 0; i < feats.length; i++) {
    const f = feats[i];
    const c = (f.geometry as { coordinates?: number[] } | null)?.coordinates;
    const p = (f.properties ?? {}) as Record<string, unknown>;
    const v = (c?.[0] ?? 0) * 1.7 + (c?.[1] ?? 0) * 3.1 + (Number(p.alt) || 0) * 1e-3 + (Number(p.rotation) || 0) * 1e-2;
    a += v;
    b += v * ((i % 97) + 1);
  }
  return `${feats.length}:${a}:${b}`;
}

export function aircraftObjects(fc: FC, baseTimeMs?: number): AltitudeObject[] {
  const it = aircraftObjectsSteps(fc, baseTimeMs, Infinity);
  let r = it.next();
  while (!r.done) r = it.next();
  return r.value;
}

const BUILD_SLICE = 1500;

export function* aircraftObjectsSteps(
  fc: FC,
  baseTimeMs?: number,
  slice = BUILD_SLICE,
): Generator<void, AltitudeObject[], void> {
  const out: AltitudeObject[] = [];
  const parkedAt = new Map<string, number>();
  let n = 0;
  for (const f of fc?.features ?? []) {
    if (++n % slice === 0) yield;
    let p = pointOf(f);
    if (!p) continue;
    const props = (f.properties ?? {}) as Record<string, unknown>;
    const icon = String(props.iconId ?? '');
    const spd = Number(props.spd);
    const heliIcon = /Heli/i.test(icon);
    const reported = Number(props.alt) || 0;
    const belowGround = reported > 0 && reported <= (Number(props.gnd) || 0);
    let altM = plausibleAircraftAltitude(reported > 0 ? reported - (Number(props.gnd) || 0) : reported, spd);
    if (isGrounded(altM, Number.isFinite(spd) ? spd : null, heliIcon && altM <= 6000)) altM = 0;
    const parked = altM <= 0 && (spd || 0) < 40;
    const shape = aircraftShape(props.model, icon, altM <= 6000 && (spd || 0) <= 200);
    const heli = isHeliMesh(shape.mesh);
    const altGuessed = altM <= 0 && spd >= 200 && spd <= MAX_AIRCRAFT_KNOTS;
    if (altGuessed) altM = belowGround ? 150 : heightFromSpeed(spd);
    if (parked) {
      const key = `${p[0]},${p[1]}`;
      const k = parkedAt.get(key) ?? 0;
      parkedAt.set(key, k + 1);
      if (k > 0) {
        const r = (40 * Math.sqrt(k)) / 111_320;
        const a = k * 2.39996;
        p = [p[0] + (r * Math.sin(a)) / Math.max(0.05, Math.cos(p[1] * DEG)), p[1] + r * Math.cos(a)];
      }
    }
    out.push({
      ...(altGuessed ? { altGuessed: true } : {}),
      lng: p[0],
      lat: p[1],
      altM,
      headingDeg: Number(props.rotation) || 0,
      mesh: shape.mesh,
      color: parked
        ? hexToRgb(GROUNDED_GREY)!
        : heli
          ? lighten(colourForIcon(icon), 0.25)
          : colourForIcon(icon),
      scale: shape.size * (/Potus/i.test(icon) ? 1.35 : 1) * (parked ? 0.5 : 1),
      alpha: parked ? 0.55 : 1,
      ...(baseTimeMs != null && Number(props.spd) >= 40 && Number(props.spd) <= MAX_AIRCRAFT_KNOTS
        ? {
            speedRadS: (Number(props.spd) * KNOT_MPS) / EARTH_RADIUS_M,
            baseTimeMs: seenAtMs(props.ts, baseTimeMs),
          }
        : {}),
      props,
    });
  }
  return out;
}


type Mat4 = ArrayLike<number>;

export function invert4(m: Mat4): number[] | null {
  const [a00, a01, a02, a03, a10, a11, a12, a13, a20, a21, a22, a23, a30, a31, a32, a33] = Array.from(m);
  const b00 = a00 * a11 - a01 * a10;
  const b01 = a00 * a12 - a02 * a10;
  const b02 = a00 * a13 - a03 * a10;
  const b03 = a01 * a12 - a02 * a11;
  const b04 = a01 * a13 - a03 * a11;
  const b05 = a02 * a13 - a03 * a12;
  const b06 = a20 * a31 - a21 * a30;
  const b07 = a20 * a32 - a22 * a30;
  const b08 = a20 * a33 - a23 * a30;
  const b09 = a21 * a32 - a22 * a31;
  const b10 = a21 * a33 - a23 * a31;
  const b11 = a22 * a33 - a23 * a32;
  let det = b00 * b11 - b01 * b10 + b02 * b09 + b03 * b08 - b04 * b07 + b05 * b06;
  if (!det) return null;
  det = 1 / det;
  return [
    (a11 * b11 - a12 * b10 + a13 * b09) * det,
    (a02 * b10 - a01 * b11 - a03 * b09) * det,
    (a31 * b05 - a32 * b04 + a33 * b03) * det,
    (a22 * b04 - a21 * b05 - a23 * b03) * det,
    (a12 * b08 - a10 * b11 - a13 * b07) * det,
    (a00 * b11 - a02 * b08 + a03 * b07) * det,
    (a32 * b02 - a30 * b05 - a33 * b01) * det,
    (a20 * b05 - a22 * b02 + a23 * b01) * det,
    (a10 * b10 - a11 * b08 + a13 * b06) * det,
    (a01 * b08 - a00 * b10 - a03 * b06) * det,
    (a30 * b04 - a31 * b02 + a33 * b00) * det,
    (a21 * b02 - a20 * b04 - a23 * b00) * det,
    (a11 * b07 - a10 * b09 - a12 * b06) * det,
    (a00 * b09 - a01 * b07 + a02 * b06) * det,
    (a31 * b01 - a30 * b03 - a32 * b00) * det,
    (a20 * b03 - a21 * b01 + a22 * b00) * det,
  ];
}

export function spherePoint(lng: number, lat: number): Vec3 {
  const l = lng * DEG;
  const p = lat * DEG;
  return [Math.sin(l) * Math.cos(p), Math.sin(p), Math.cos(l) * Math.cos(p)];
}

export function hiddenByPlanet(eye: Vec3, point: Vec3, radius = 0.9999): boolean {
  const d: Vec3 = [point[0] - eye[0], point[1] - eye[1], point[2] - eye[2]];
  const a = d[0] * d[0] + d[1] * d[1] + d[2] * d[2];
  const b = 2 * (eye[0] * d[0] + eye[1] * d[1] + eye[2] * d[2]);
  const c = eye[0] * eye[0] + eye[1] * eye[1] + eye[2] * eye[2] - radius * radius;
  const disc = b * b - 4 * a * c;
  if (disc <= 0 || a === 0) return false;
  const t = (-b - Math.sqrt(disc)) / (2 * a);
  return t > 0 && t < 1;
}


export function buildLodMesh(kind: AircraftMesh, topsOnly = false): Float32Array {
  const m: MeshBuilder = [];
  if (kind === 'heli') {
    slab(m, [[0, 0.4], [-0.11, 0.34], [-0.17, 0.18], [-0.17, -0.02], [-0.1, -0.2], [0.1, -0.2], [0.17, -0.02], [0.17, 0.18], [0.11, 0.34]], -0.04, 0.05, 0);
    slab(m, [[-0.045, -0.86], [0.045, -0.86], [0.05, -0.15], [-0.05, -0.15]], -0.02, 0.04, 0);
    slab(m, [[-0.17, -0.8], [0.17, -0.8], [0.17, -0.73], [-0.17, -0.73]], -0.02, 0.04, 0);
    for (let i = 0; i < 2; i++) slab(m, bladeXY(0, 0.05, Math.PI / 4 + (i * Math.PI) / 2, 0.62, 0.035), 0.05, 0.07, 2);
  } else if (kind !== 'plane') {
    for (const v of aircraftSilhouette(kind)) m.push(v);
  } else {
    slab(m, [[-0.09, -0.58], [0.09, -0.58], [0.09, 0.45], [0, 0.64], [-0.09, 0.45]], -0.03, 0.05, 0);
    slab(m, [[0, 0.22], [0.66, -0.12], [0.66, -0.25], [0, -0.06], [-0.66, -0.25], [-0.66, -0.12]], -0.02, 0.04, 0);
    slab(m, [[0, -0.36], [0.28, -0.56], [0.28, -0.64], [0, -0.52], [-0.28, -0.64], [-0.28, -0.56]], -0.02, 0.04, 0);
  }
  const sides: number[] = [];
  const tops: { z: number; t: number[] }[] = [];
  for (let i = 0; i < m.length; i += 21) {
    const t = m.slice(i, i + 21);
    const nz = t[5];
    if (nz < -0.5) continue;
    if (nz > 0.5) tops.push({ z: t[2], t });
    else sides.push(...t);
  }
  tops.sort((a, b) => a.z - b.z);
  return new Float32Array([...(topsOnly ? [] : sides), ...tops.flatMap((x) => x.t)]);
}

function footprint(data: Float32Array): number {
  let x0 = Infinity;
  let x1 = -Infinity;
  let y0 = Infinity;
  let y1 = -Infinity;
  for (let i = 0; i < data.length; i += 7) {
    x0 = Math.min(x0, data[i]);
    x1 = Math.max(x1, data[i]);
    y0 = Math.min(y0, data[i + 1]);
    y1 = Math.max(y1, data[i + 1]);
  }
  return Math.max(x1 - x0, y1 - y0);
}
const KNOT_MPS = 0.5144;
const MAX_AIRCRAFT_KNOTS = 1200;
const MAX_SAT_KNOTS = 16_500;
const MAX_TRAVEL_S = 360;
const TRAVEL_EASE_S = 240;
const LOW_ALT_M = 6000;
const LOW_WINDOW_S = 330;
const SLOW_LOW_KT = 120;
const SLOW_LOW_ALT_M = 1500;
const SLOW_LOW_TRUST = 0.3;
const ARRIVAL_AGE_MAX_S = 120;
const CRUISE_WINDOW_S = MAX_TRAVEL_S + TRAVEL_EASE_S;
const lowFull = (w: number) => 0.6 * w;
const lowEase = (w: number) => 0.4 * w;
const EPOCH_MS = Date.now();
const CATCH_UP_S = 2.5;
const MAX_CATCH_UP_RAD = 0.01;
const FADE_IN_S = 1.2;
const FADE_STAGGER_S = 3;
const LEAVE_S = 1.2;
const CROSS_FADE_S = 2;
const LONG_CROSS_FADE_S = 3;
const LOW_TURN_PX = 40;
const CALM_MAX_PX = 48;
const CALM_PX_S = 0.2;
const CALM_MIN_PX_S = 0.1;
const CATCH_BUDGET_MS = 6;
const CATCH_START_MS_PER_OBJ = 0.006;
const SMALL_TURN_PX = 60;
const CRUISE_TURN_ALT_M = 6000;
const LAG_EXTRA = 0.5;
const AIR_GLIDE_S = 240;
function lagSecs(dist: number, speed: number, maxS = AIR_GLIDE_S): number {
  const v = Math.max(speed, 1e-9);
  const easy = (1.5 * dist) / (LAG_EXTRA * v);
  return easy <= maxS ? easy : Math.max(maxS, (1.5 * dist) / (1.5 * LAG_EXTRA * v));
}
const STRAIGHT_LAG_S = 180;
const STRAIGHT_GLIDE_S = 360;
const CALM_CRAB_S = 480;
const SIDEWAYS_MAX_SHARE = 0.7;
const SIDEWAYS_MIN_S_PER_RAD = 1.5 / SIDEWAYS_MAX_SHARE;
const SIDEWAYS_FIT_S = 130;
const SMALL_GLIDE_PX = 20;
function fadeStagger(id: unknown): number {
  const str = String(id ?? '');
  let h = 2166136261;
  for (let i = 0; i < str.length; i++) h = Math.imul(h ^ str.charCodeAt(i), 16777619);
  return ((h >>> 0) / 4294967296) * FADE_STAGGER_S;
}
const SAT_MIN_RATE = 100 / EARTH_RADIUS_M;
const SAT_GLIDE_RATE = 1000 / EARTH_RADIUS_M;
const SAT_SPREAD_S = 60;
const SAT_HEIGHT_GLIDE_S = 30;
const TAXI_RATE = 25 / EARTH_RADIUS_M;
const SEL_SAT_PX = 26;
const LOD_ZOOM = 5.2;
const MID_ZOOM = 7.6;
const FLAT_LOD_ZOOM = 3.5;
const GROUND_ROLL_S = 45;
const SKIM_ALT_M = 45;
const PARKED_STILL_M = 40;
const ROLL_ALPHA = 0.99;
const CATCH_CHUNK = 2000;
const CATCH_MIN = 100;
const LOD_AREA_MATCH = 0.95;

function buildMesh(kind: AltitudeMesh): Float32Array {
  const m: MeshBuilder = [];
  if (isSatellite(kind)) return buildSatelliteMesh(kind);
  if (kind !== 'heli') return buildAircraftMesh(kind);
  loft(m, [
    [0.42, 0.015, -0.03, 0.0],
    [0.38, 0.09, -0.11, 0.05],
    [0.3, 0.145, -0.15, 0.11],
    [0.16, 0.17, -0.16, 0.15],
    [0.0, 0.17, -0.16, 0.16],
    [-0.14, 0.14, -0.13, 0.15],
    [-0.24, 0.08, -0.05, 0.12],
    [-0.3, 0.05, 0.0, 0.1],
  ], 0);
  loft(m, [
    [-0.29, 0.045, 0.01, 0.095],
    [-0.6, 0.032, 0.035, 0.085],
    [-0.9, 0.02, 0.05, 0.08],
  ], 0, 8);
  slab(m, [[-0.1, 0.34], [0.1, 0.34], [0.15, 0.2], [0.13, 0.12], [-0.13, 0.12], [-0.15, 0.2]], 0.06, 0.135, TINT.dark);
  fin(m, [[-0.82, 0.07], [-0.93, 0.07], [-0.98, 0.27], [-0.9, 0.27]], -0.012, 0.012, 0);
  box(m, -0.17, 0.17, -0.78, -0.72, 0.05, 0.065, 0);
  fin(m, bladeXY(-0.93, 0.18, Math.PI / 4, 0.11, 0.014), 0.016, 0.026, 2);
  fin(m, bladeXY(-0.93, 0.18, -Math.PI / 4, 0.11, 0.014), 0.016, 0.026, 2);
  for (const sx of [-1, 1]) {
    box(m, sx > 0 ? 0.13 : -0.16, sx > 0 ? 0.16 : -0.13, -0.2, 0.3, -0.27, -0.24, 0);
    box(m, sx > 0 ? 0.1 : -0.14, sx > 0 ? 0.14 : -0.1, 0.14, 0.17, -0.25, -0.13, 0);
    box(m, sx > 0 ? 0.1 : -0.14, sx > 0 ? 0.14 : -0.1, -0.1, -0.07, -0.25, -0.12, 0);
  }
  box(m, -0.025, 0.025, 0.0, 0.05, 0.15, 0.22, 0);
  for (let i = 0; i < 2; i++) slab(m, bladeXY(0, 0.025, Math.PI / 4 + (i * Math.PI) / 2, 0.64, 0.028), 0.215, 0.23, 2);
  return new Float32Array(m);
}


const PLACE_GLSL = `
layout(location=3) in vec4 i_up;    // unit up (= position on the unit sphere), k = 1 + alt / R
layout(location=4) in vec4 i_east;  // east, cos(heading)
layout(location=5) in vec4 i_north; // north, sin(heading)
layout(location=6) in vec4 i_merc;  // mercator x, y, units per Earth radius, altitude
layout(location=7) in vec4 i_color; // rgb, alpha
layout(location=8) in vec4 i_light; // Sun in the model frame, sunlit fraction (-1: aircraft)
layout(location=9) in vec4 i_misc;  // size factor, aircraft flag, object index, altitude (m)
layout(location=10) in vec4 i_catch; // drawn-minus-reported offset north, east (radii), arrival time, glide seconds
layout(location=11) in vec4 i_motion; // ground speed (radii/s), report time (s)
uniform mat4 u_main;
uniform mat4 u_fallback;
uniform float u_t;
uniform vec2 u_viewport;
uniform vec3 u_eye;
uniform float u_occlude;
uniform float u_w_ref;
uniform float u_sel_mode;
uniform float u_unselected_alpha;
uniform float u_sel_index;
uniform float u_now;

// Aircraft move on between reports, along their heading (dead reckoning).
// Seconds of full-speed motion done by wall time at since the report: full speed for
// MAX_TRAVEL_S, then easing to a stop (a late feed should not freeze the sky at once).
// Aircraft carry their own window in i_light.x (full speed for 60% of it, easing over the rest).
float travelTime(float at) {
  float dt = max(at - i_motion.y, 0.0);
  bool own = i_misc.y > 0.5 && i_light.x > 0.0;
  float A = own ? 0.6 * i_light.x : ${MAX_TRAVEL_S.toFixed(1)};
  float T = own ? 0.4 * i_light.x : ${TRAVEL_EASE_S.toFixed(1)};
  return dt <= A ? dt : A + T * (1.0 - exp(-(dt - A) / T));
}
float travel() {
  if (i_motion.x <= 0.0) return 0.0;
  float t = travelTime(u_now);
  // Along-track part of a new report's correction. A lead runs off with the distance
  // travelled, not the clock (taken off while the aircraft eases to a stop, it would pull it
  // backwards), at no more than half its own travel: it only ever slows it. A lag adds speed,
  // so it runs off on the clock.
  float along = 0.0;
  if (i_motion.z > 0.0) {
    float a = travelTime(i_catch.z);
    float b = max(travelTime(i_catch.z + i_motion.w), a + 3.0 * i_motion.z / i_motion.x);
    along = i_motion.z * (1.0 - smoothstep(a, b, t));
  } else if (i_motion.z < 0.0) {
    along = i_motion.z * (1.0 - smoothstep(i_catch.z, i_catch.z + i_motion.w, u_now));
  }
  return i_motion.x * t + along;
}
// d travelTime / d wall time: 1 at full speed, falling while it eases to a stop.
float travelRate(float at) {
  float dt = at - i_motion.y;
  if (dt < 0.0) return 0.0;
  bool own = i_misc.y > 0.5 && i_light.x > 0.0;
  float A = own ? 0.6 * i_light.x : ${MAX_TRAVEL_S.toFixed(1)};
  float T = own ? 0.4 * i_light.x : ${TRAVEL_EASE_S.toFixed(1)};
  return dt <= A ? 1.0 : exp(-(dt - A) / T);
}
// Rate of smoothstep(e0, e1, x) at x.
float smoothRate(float e0, float e1, float x) {
  if (e1 <= e0) return 0.0;
  float u = clamp((x - e0) / (e1 - e0), 0.0, 1.0);
  return 6.0 * u * (1.0 - u) / (e1 - e0);
}
// On a take-off or landing roll (marked by its opacity): 0 while it rolls, rising to 1 over
// 20 s once its window is used up, when it is drawn as parked (it has stopped or taken off).
float rollStop() {
  if (i_misc.y < 0.5 || abs(i_color.a - ${ROLL_ALPHA.toFixed(2)}) > 0.004) return 0.0;
  float dt = max(u_now - i_motion.y, 0.0);
  return smoothstep(i_light.x + 5.0, i_light.x + 25.0, dt);
}
const vec3 GROUND_GREY = vec3(${hexToRgb(GROUNDED_GREY)!.map((c) => c.toFixed(3)).join(', ')});
// A new report glides in: the offset from where the aircraft was drawn fades out.
bool fading() { return i_motion.z == 0.0 && i_motion.w < 0.0; }
// Left its feed: fading out where it is drawn over i_motion.w seconds, then gone.
bool leaving() { return i_motion.z == 0.0 && i_motion.w > 0.0 && i_catch.x == 0.0 && i_catch.y == 0.0; }
float leaveAlpha() { return leaving() ? 1.0 - smoothstep(i_catch.z, i_catch.z + i_motion.w, u_now) : 1.0; }
vec2 catchUp() {
  // Fading in: i_catch.xy is where it was drawn before (for the fading-out copy), not a glide.
  if (fading() || (i_catch.x == 0.0 && i_catch.y == 0.0)) return vec2(0.0);
  return i_catch.xy * (1.0 - smoothstep(i_catch.z, i_catch.z + i_catch.w, u_now));
}
// How far (radians) an aircraft's drawn motion turns from its reported heading, right
// positive: its correction glides add sideways and along-track speed, and a model pointed
// along its report would crab across the screen. Pointed along its real motion, a sideways
// glide reads as a gentle turn. (Capped at 35 degrees, so one nearly stopped never turns
// sideways.)
float crabAngle() {
  if (i_misc.y < 0.5 || i_motion.x <= 0.0 || fading()) return 0.0;
  float rate = travelRate(u_now);
  float vf = i_motion.x * rate;
  if (i_motion.z > 0.0) {
    float t = travelTime(u_now);
    float a = travelTime(i_catch.z);
    float b = max(travelTime(i_catch.z + i_motion.w), a + 3.0 * i_motion.z / i_motion.x);
    vf -= i_motion.z * smoothRate(a, b, t) * rate;
  } else if (i_motion.z < 0.0) {
    vf -= i_motion.z * smoothRate(i_catch.z, i_catch.z + i_motion.w, u_now);
  }
  vec2 v = (i_catch.x == 0.0 && i_catch.y == 0.0) ? vec2(0.0) : -i_catch.xy * smoothRate(i_catch.z, i_catch.z + i_catch.w, u_now);
  float ch = i_east.w;
  float sh = i_north.w;
  vf += ch * v.x + sh * v.y;
  float lat = -sh * v.x + ch * v.y;
  if (vf <= 0.0) return 0.0;
  return clamp(atan(lat, vf), -0.61, 0.61);
}
vec3 movedUp(float th, vec2 off) {
  if (th == 0.0 && off == vec2(0.0)) return i_up.xyz;
  vec3 dir = i_north.xyz * i_east.w + i_east.xyz * i_north.w;
  // Along the great circle (satellites cover a lot of ground between reports).
  return normalize(i_up.xyz * cos(th) + dir * sin(th) + i_north.xyz * off.x + i_east.xyz * off.y);
}
// Aircraft: a new report's height change glides in (i_light.y radii over i_light.z s from
// i_catch.z); a fading-out copy keeps the old height.
// Satellites keep theirs in i_light.w, over SAT_HEIGHT_GLIDE_S.
float heightLeft(bool ghost) {
  bool air = i_misc.y > 0.5;
  float dk = air ? i_light.y : i_light.w;
  if (dk == 0.0) return 0.0;
  if (ghost) return dk;
  if (fading()) return 0.0;
  float dur = air ? i_light.z : ${SAT_HEIGHT_GLIDE_S.toFixed(1)};
  return dk * (1.0 - smoothstep(i_catch.z, i_catch.z + dur, u_now));
}
vec2 movedMerc(float th, vec2 off) {
  return i_merc.xy + i_merc.z * (sin(th) * vec2(i_north.w, -i_east.w) + vec2(off.y, -off.x));
}

vec4 blendCam(vec4 g, vec4 f) {
  if (u_t > 0.999) return g;
  if (u_t < 0.001) return f;
  return mix(f, g, u_t);
}
vec4 projPoint(vec3 g, vec3 f) { return blendCam(u_main * vec4(g, 1.0), u_fallback * vec4(f, 1.0)); }
vec4 projDir(vec3 g, vec3 f) { return blendCam(u_main * vec4(g, 0.0), u_fallback * vec4(f, 0.0)); }

// By slot: instance data keeps no list index, so a feed growing or shrinking does not
// change (and re-upload) every later instance.
bool isSelected() { return u_sel_mode > 0.5 && abs(float(gl_InstanceID) - u_sel_index) < 0.5; }

// True when the planet blocks the straight line from the camera to p.
bool hiddenByPlanet(vec3 p) {
  if (u_occlude < 0.5) return false;
  vec3 d = p - u_eye;
  float a = dot(d, d);
  float b = 2.0 * dot(u_eye, d);
  float c = dot(u_eye, u_eye) - 0.9998; // radius 0.9999: ground objects hide right at the horizon
  float disc = b * b - 4.0 * a * c;
  if (disc <= 0.0) return false;
  float t = (-b - sqrt(disc)) / (2.0 * a);
  return t > 0.0 && t < 1.0;
}

// Monotonic depth from clip w, so models occlude each other correctly; kept inside the
// depth range because a geostationary satellite can sit beyond the camera's far plane.
vec4 withDepth(vec4 p) {
  float zn = 1.0 - 2.0 / (1.0 + max(p.w, 1e-6) / u_w_ref);
  return vec4(p.xy, zn * p.w, p.w);
}
const vec4 OFFSCREEN = vec4(2.0, 2.0, 2.0, 1.0);
`;

const MODEL_VS = `#version 300 es
precision highp float;
layout(location=0) in vec3 a_pos;
layout(location=1) in vec3 a_normal;
layout(location=2) in float a_tint;
${PLACE_GLSL}
uniform float u_base_px;
uniform float u_aircraft_alpha;
uniform float u_sat_alpha;
uniform float u_parked_scale;
uniform float u_cull; // > 0: skip aircraft whose centre is this far (NDC) beyond the screen edge
uniform float u_real_px;
uniform float u_air_depth;
uniform vec3 u_panel;
uniform float u_ghost; // 1: draw the fading-out copy of each object fading in elsewhere
uniform vec3 u_sun; // towards the Sun, globe frame
out vec4 v_color;

// How much of the Sun a point (Earth radii from the centre) sees: 0 in Earth's shadow
// (a cylinder behind the planet), with a soft edge. As sunlitFraction().
float sunlit(vec3 p) {
  float along = dot(p, u_sun);
  if (along >= 0.0) return 1.0;
  return smoothstep(0.985, 1.015, length(p - along * u_sun));
}

float screenLen(vec4 c, vec4 a) {
  return length((a.xy * c.w - c.xy * a.w) / (c.w * c.w) * u_viewport * 0.5);
}

void main() {
  bool sel = isSelected();
  if (i_misc.x <= 0.0) { gl_Position = OFFSCREEN; return; } // an empty slot
  bool ghost = u_ghost > 0.5;
  if (leaving() && (ghost || u_now > i_catch.z + i_motion.w)) { gl_Position = OFFSCREEN; return; }
  // The fading-out copy: only while its object fades in, at the place it was drawn before.
  if (ghost && (!fading() || (i_catch.x == 0.0 && i_catch.y == 0.0) || u_now > i_catch.z - i_motion.w)) {
    gl_Position = OFFSCREEN;
    return;
  }
  float th = travel();
  vec2 off = ghost ? i_catch.xy : catchUp();
  vec3 up = movedUp(th, off);
  float dh = heightLeft(ghost);
  vec3 P = up * (i_up.w + dh);
  if (hiddenByPlanet(P)) { gl_Position = OFFSCREEN; return; }
  vec4 c = projPoint(P, vec3(movedMerc(th, off), i_merc.w + dh * i_merc.z));
  if (c.w <= 1e-9) { gl_Position = OFFSCREEN; return; }
  // Zoomed in, most aircraft are off screen: skip the rest (size, orientation, lighting) for
  // those well beyond the edges. (Small there; the selected one is always drawn in full.)
  if (u_cull > 0.0 && !sel && i_misc.y > 0.5 && any(greaterThan(abs(c.xy / c.w), vec2(1.0 + u_cull)))) {
    gl_Position = OFFSCREEN;
    return;
  }
  float ch = i_east.w;
  float sh = i_north.w;
  float crab = ghost ? 0.0 : crabAngle();
  if (crab != 0.0) {
    float cc = cos(crab);
    float sc = sin(crab);
    float c2 = ch * cc - sh * sc;
    sh = sh * cc + ch * sc;
    ch = c2;
  }
  float mu = i_merc.z;
  vec3 right = i_east.xyz * ch - i_north.xyz * sh;
  vec3 fwd = i_north.xyz * ch + i_east.xyz * sh;
  // Flat camera: east is +x, north is -y, up is +z, all in mercator units.
  vec4 aR = projDir(right, vec3(ch * mu, sh * mu, 0.0));
  vec4 aF = projDir(fwd, vec3(sh * mu, -ch * mu, 0.0));
  vec4 aU = projDir(up, vec3(0.0, 0.0, mu));
  float ppu = max(max(screenLen(c, aR), screenLen(c, aF)), screenLen(c, aU));
  bool aircraft = i_misc.y > 0.5;
  // Satellites shrink a little with distance so the planet's near side stands forward.
  // Aircraft do too, gently, once the camera is tilted (u_air_depth), so a tilted view keeps depth.
  float depth = aircraft ? mix(1.0, clamp(sqrt(u_w_ref / c.w), 0.75, 1.15), u_air_depth) : clamp(sqrt(u_w_ref / c.w), 0.7, 1.2);
  float px = u_base_px * i_misc.x * depth * (sel ? 1.5 : 1.0);
  // Parked aircraft (the faint ones) shrink further below zoom 12, so a busy apron is a row
  // of small shapes rather than one blob.
  if (aircraft && !sel && i_color.a < 0.6) px *= u_parked_scale;
  float rs = aircraft && !sel ? rollStop() : 0.0;
  if (rs > 0.0) px *= mix(1.0, 0.5 * u_parked_scale, rs);
  if (aircraft) px = max(px, u_real_px * depth);
  // Far orbits never shrink below a readable size; a selected one stands out further (easy
  // to find beside its popup, even dark in Earth's shadow).
  if (!aircraft) px = max(px, sel ? ${SEL_SAT_PX.toFixed(1)} : 9.0);
  else if (sel) px = max(px, 20.0); // a selected aircraft is easy to find, even zoomed out
  float s = px / max(ppu, 1e-12);
  vec3 pos = a_pos;
  vec3 nrm = a_normal;
  if (!aircraft && a_tint > 0.2 && a_tint < 1.1 && u_occlude > 0.5) {
    // Solar panels turn about the strut (model x) towards the camera, so a satellite near
    // the horizon still shows its panels instead of a thin edge-on line.
    vec3 v = u_eye - P;
    vec2 yz = vec2(dot(v, fwd), dot(v, up));
    float L = length(yz);
    if (L > 1e-9) {
      yz /= L;
      if (yz.y < 0.0) yz = -yz;
      float cr = yz.y;
      float sr = -yz.x;
      pos = vec3(pos.x, pos.y * cr - pos.z * sr, pos.y * sr + pos.z * cr);
      nrm = vec3(nrm.x, nrm.y * cr - nrm.z * sr, nrm.y * sr + nrm.z * cr);
    }
  }
  gl_Position = withDepth(c + (aR * pos.x + aF * pos.y + aU * pos.z) * s);

  vec3 n = normalize(nrm);
  float panel = a_tint > 0.5 && a_tint < 1.5 ? 1.0 : 0.0;
  bool rotor = aircraft && a_tint > 1.5 && a_tint < 2.5;
  vec3 base = mix(mix(i_color.rgb, GROUND_GREY, rs), u_panel, panel);
  bool glow = !aircraft && (a_tint > 5.5 || (a_tint > 0.2 && a_tint < 0.5));
  // Aircraft: engines and struts a lighter shade of its colour, glass and intakes a dark one.
  if (aircraft && a_tint > 2.5) base = a_tint < 3.5 ? mix(base, vec3(1.0), 0.38) : base * 0.22;
  if (!aircraft && a_tint > 6.5) base = mix(base, vec3(1.0), 0.3);
  if (!aircraft && a_tint > 2.5 && !glow) {
    base = a_tint < 3.5 ? vec3(0.84, 0.88, 0.94) : a_tint < 4.5 ? vec3(0.95, 0.7, 0.3) : vec3(0.06, 0.08, 0.12);
  }
  if (sel) base = base + (1.0 - base) * 0.35;
  vec3 rgb;
  if (aircraft) {
    // Aircraft: a fixed key light keeps them readable by day and by night.
    float d = max(dot(n, normalize(vec3(-0.35, 0.45, 0.82))), 0.0);
    rgb = rotor ? vec3(0.78, 0.84, 0.9) : base * (0.6 + 0.5 * d);
  } else {
    // Satellites: lit by the real Sun as seen from where they are drawn
    // (0 inside Earth's shadow). Panels facing the Sun glint.
    // A selected satellite stays readable even inside Earth's shadow.
    // Sunlight where it is drawn now (it moves hundreds of km between reports).
    float sun = sunlit(P);
    float lit = sel || glow ? max(sun, 0.85) : sun;
    float d = max(dot(n, i_light.xyz), 0.0);
    rgb = base * mix(0.74 + 0.3 * max(n.z, 0.0), 0.6 + 0.7 * d, lit) + panel * lit * pow(d, 6.0) * 0.45;
    // In eclipse: part drained of colour (panels too), darker, with a cool cast, but the
    // shape and colour still tell what it is.
    float lum = dot(rgb, vec3(0.3, 0.59, 0.11));
    rgb = mix(mix(vec3(lum), rgb, 0.95) * vec3(0.8, 0.84, 1.0) * 0.85, rgb, lit);
    // In Earth's shadow a faint cool rim on the edges turned from the camera keeps it
    // findable against space without lighting it up.
    if (u_occlude > 0.5) {
      vec3 v = normalize(u_eye - P);
      vec3 vm = vec3(dot(v, right), dot(v, fwd), dot(v, up));
      float rim = pow(1.0 - abs(dot(n, normalize(vm))), 2.0);
      rgb += vec3(0.14, 0.22, 0.34) * rim * (1.0 - lit);
    }
  }
  // Aircraft fade a little while zoomed far out, where thousands overlap the map below.
  float a = sel ? 1.0 : i_color.a * (aircraft ? u_aircraft_alpha : u_sat_alpha);
  // Parked aircraft are faint when zoomed out (aprons full of them) and firmer close up,
  // where overlapping see-through models smear together.
  bool parked = aircraft && i_color.a < 0.6;
  if (parked && !sel) a = mix(i_color.a, 0.85, clamp((u_parked_scale - 0.55) / 0.45, 0.0, 1.0)) * u_aircraft_alpha;
  if (rs > 0.0) a = mix(a, mix(0.55, 0.85, clamp((u_parked_scale - 0.55) / 0.45, 0.0, 1.0)) * u_aircraft_alpha, rs);
  // Rotor blades: slightly see-through, as spinning blades look.
  if (rotor) a *= parked ? 0.6 : 0.85;
  // A report too far off to glide fades in at its new place.
  if (fading()) {
    float f = smoothstep(i_catch.z, i_catch.z - i_motion.w, u_now);
    a *= ghost ? 1.0 - f : f;
  }
  if (u_sel_mode > 0.5 && !sel) a *= u_unselected_alpha;
  a *= leaveAlpha();
  v_color = vec4(min(rgb, vec3(1.0)), a);
}`;

const MODEL_FS = `#version 300 es
precision mediump float;
in vec4 v_color;
out vec4 fragColor;
void main() { fragColor = vec4(v_color.rgb * v_color.a, v_color.a); }`;

const LINE_VS = `#version 300 es
precision highp float;
layout(location=0) in float a_end;
${PLACE_GLSL}
uniform float u_tethers;
out vec4 v_color;
void main() {
  bool sel = isSelected();
  bool aircraft = i_misc.y > 0.5;
  bool show = sel || (u_sel_mode < 0.5 && aircraft && u_tethers > 0.0 && i_misc.w > 50.0);
  float th = travel();
  vec2 off = catchUp();
  vec3 up = movedUp(th, off);
  vec2 merc = movedMerc(th, off);
  float dh = heightLeft(false);
  vec3 P = up * (i_up.w + dh);
  // Hidden when either end is behind the planet: a line to a far-side ground point
  // would otherwise be drawn straight across the near side.
  if (!show || hiddenByPlanet(P) || hiddenByPlanet(up * 1.0005)) { gl_Position = OFFSCREEN; return; }
  vec4 top = projPoint(P, vec3(merc, i_merc.w + dh * i_merc.z));
  vec4 bottom = projPoint(up, vec3(merc, 0.0));
  if (top.w <= 1e-9 || bottom.w <= 1e-9) { gl_Position = OFFSCREEN; return; }
  // Zoomed in, a high aircraft's line can span the whole view: keep lines short and on screen.
  vec2 ts = top.xy / top.w;
  float len = length((ts - bottom.xy / bottom.w) * u_viewport * 0.5);
  float fade = (sel ? 1.0 : (1.0 - smoothstep(120.0, 360.0, len)) * u_tethers) * leaveAlpha();
  if (fade <= 0.0 || (!sel && (abs(ts.x) > 1.05 || abs(ts.y) > 1.05))) { gl_Position = OFFSCREEN; return; }
  gl_Position = withDepth(a_end > 0.5 ? top : bottom);
  vec3 lc = i_color.rgb * 0.6 + 0.4; // lighter than the model so it reads on the map
  float a = (sel ? 0.95 : 0.5) * (a_end > 0.5 ? 1.0 : 0.3) * fade;
  v_color = vec4(lc, a);
}`;

const LINE_FS = MODEL_FS;

function compile(gl: WebGL2RenderingContext, vs: string, fs: string): WebGLProgram | null {
  const prog = gl.createProgram();
  if (!prog) return null;
  for (const [type, src] of [
    [gl.VERTEX_SHADER, vs],
    [gl.FRAGMENT_SHADER, fs],
  ] as const) {
    const sh = gl.createShader(type);
    if (!sh) return null;
    gl.shaderSource(sh, src);
    gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
      console.warn('[globe 3D] shader error', gl.getShaderInfoLog(sh));
      return null;
    }
    gl.attachShader(prog, sh);
    gl.deleteShader(sh);
  }
  gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
    console.warn('[globe 3D] link error', gl.getProgramInfoLog(prog));
    return null;
  }
  return prog;
}


function lerpZoom(zoom: number, stops: [number, number][]): number {
  if (zoom <= stops[0][0]) return stops[0][1];
  for (let i = 1; i < stops.length; i++) {
    if (zoom <= stops[i][0]) {
      const [z0, v0] = stops[i - 1];
      const [z1, v1] = stops[i];
      return v0 + ((zoom - z0) / (z1 - z0)) * (v1 - v0);
    }
  }
  return stops[stops.length - 1][1];
}

function modelPixels(mesh: AltitudeMesh, zoom: number): number {
  if (isSatellite(mesh) && mesh !== 'station') {
    return lerpZoom(zoom, [
      [0, 12],
      [2.5, 14],
      [4, 20],
      [8, 34],
    ]);
  }
  if (mesh === 'station') {
    return lerpZoom(zoom, [
      [0, 18],
      [4, 28],
      [8, 46],
    ]);
  }
  if (isHeliMesh(mesh)) {
    return lerpZoom(zoom, [
      [0, 5.5],
      [2, 6],
      [3, 7.5],
      [5, 12],
      [8, 27],
      [11, 34],
      [14, 28],
    ]);
  }
  return lerpZoom(zoom, [
    [0, 4],
    [2, 5],
    [3, 6.5],
    [4.5, 10],
    [6, 16],
    [8, 27],
    [11, 33],
    [14, 28],
  ]);
}

const UNSELECTED_ALPHA = 0.25;

export function orbitStyle(altM: number): { size: number; alpha: number } {
  if (altM < 2_000_000) return { size: 1, alpha: 1 };
  if (altM < 30_000_000) return { size: 0.78, alpha: 1 };
  return { size: 0.62, alpha: 1 };
}

export function sunlitFraction(p: Vec3, sun: Vec3): number {
  const along = p[0] * sun[0] + p[1] * sun[1] + p[2] * sun[2];
  if (along >= 0) return 1;
  const px = p[0] - along * sun[0];
  const py = p[1] - along * sun[1];
  const pz = p[2] - along * sun[2];
  const r = Math.sqrt(px * px + py * py + pz * pz);
  const t = Math.min(1, Math.max(0, (r - 0.985) / 0.03));
  return t * t * (3 - 2 * t);
}


const MESH_ORDER: AltitudeMesh[] = [...SATELLITE_MESHES, ...AIRCRAFT_MESHES];
const INSTANCE_FLOATS = 36;
const PANEL_RGB: Vec3 = [0.16, 0.4, 0.92];
const UNIFORMS = [
  'u_main',
  'u_fallback',
  'u_t',
  'u_viewport',
  'u_eye',
  'u_occlude',
  'u_w_ref',
  'u_sel_mode',
  'u_unselected_alpha',
  'u_sel_index',
  'u_base_px',
  'u_panel',
  'u_tethers',
  'u_aircraft_alpha',
  'u_sat_alpha',
  'u_parked_scale',
  'u_cull',
  'u_real_px',
  'u_air_depth',
  'u_now',
  'u_ghost',
  'u_sun',
] as const;

type Placed = { obj: AltitudeObject; x: number; y: number; r: number; dr: number; w: number };

type Camera = {
  M: Float64Array;
  F: Float64Array;
  t: number;
  W: number;
  H: number;
  zoom: number;
  eye: Vec3 | null;
  wRef: number;
  now: number;
  airDepth: number;
  lat: number;
  gen: number;
};

function realAircraftPx(kind: AltitudeMesh, zoom: number, lat: number): number {
  if (zoom < 12 || !isAircraftMesh(kind)) return 0;
  const metresPerPx = (40_075_016 * Math.max(0.05, Math.cos(lat * DEG))) / (512 * 2 ** zoom);
  return (realMetres(kind) / metresPerPx) * smoothstep(12, 13, zoom);
}

function smoothstep(a: number, b: number, x: number): number {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
}

function moveInstance(buf: Float32Array, o: number, now: number, up: Vec3, merc: [number, number]) {
  const win = buf[o + 25] > 0.5 ? buf[o + 20] : 0;
  const th =
    travelRad(buf[o + 32], buf[o + 33], now, win) +
    alongLeft([0, 0, buf[o + 30], 0, buf[o + 34], buf[o + 35]], now, buf[o + 32], buf[o + 33], win);
  const [offN, offE] = catchUpLeft([buf[o + 28], buf[o + 29], buf[o + 30], buf[o + 31], buf[o + 34], buf[o + 35]], now);
  let ux = buf[o];
  let uy = buf[o + 1];
  let uz = buf[o + 2];
  let mx = buf[o + 12];
  let my = buf[o + 13];
  if (th || offN || offE) {
    const ce = buf[o + 7];
    const se = buf[o + 11];
    const ct = Math.cos(th);
    const st = Math.sin(th);
    ux = ux * ct + (buf[o + 8] * ce + buf[o + 4] * se) * st + buf[o + 8] * offN + buf[o + 4] * offE;
    uy = uy * ct + (buf[o + 9] * ce + buf[o + 5] * se) * st + buf[o + 9] * offN + buf[o + 5] * offE;
    uz = uz * ct + (buf[o + 10] * ce + buf[o + 6] * se) * st + buf[o + 10] * offN + buf[o + 6] * offE;
    const len = Math.hypot(ux, uy, uz);
    ux /= len;
    uy /= len;
    uz /= len;
    mx += buf[o + 14] * (st * se + offE);
    my -= buf[o + 14] * (st * ce + offN);
  }
  up[0] = ux;
  up[1] = uy;
  up[2] = uz;
  merc[0] = mx;
  merc[1] = my;
}

function drawnK(buf: Float32Array, o: number, now: number): number {
  const k = buf[o + 3];
  const air = buf[o + 25] > 0.5;
  const dk = air ? buf[o + 21] : buf[o + 23];
  if (!dk) return k;
  if (buf[o + 34] === 0 && buf[o + 35] < 0) return k;
  const dur = air ? buf[o + 22] : SAT_HEIGHT_GLIDE_S;
  return k + dk * (1 - smoothstep(buf[o + 30], buf[o + 30] + dur, now));
}

function flatZ(buf: Float32Array, o: number, k: number): number {
  return buf[o + 15] + (k - buf[o + 3]) * buf[o + 14];
}

function travelRate(t0: number, now: number, low = 0): number {
  const A = low > 0 ? lowFull(low) : MAX_TRAVEL_S;
  const T = low > 0 ? lowEase(low) : TRAVEL_EASE_S;
  const dt = Math.max(0, now - t0);
  return dt <= A ? 1 : Math.exp(-(dt - A) / T);
}

function travelTime(t0: number, now: number, low = 0): number {
  const A = low > 0 ? lowFull(low) : MAX_TRAVEL_S;
  const T = low > 0 ? lowEase(low) : TRAVEL_EASE_S;
  const dt = Math.max(0, now - t0);
  return dt <= A ? dt : A + T * (1 - Math.exp(-(dt - A) / T));
}

function travelRad(speed: number, t0: number, now: number, low = 0): number {
  if (speed <= 0) return 0;
  return speed * travelTime(t0, now, low);
}

function frameAt(lng: number, lat: number): [Vec3, Vec3, Vec3] {
  const lam = lng * DEG;
  const phi = Math.max(-90, Math.min(90, lat)) * DEG;
  return [
    spherePoint(lng, lat),
    [Math.cos(lam), 0, -Math.sin(lam)],
    [-Math.sin(lam) * Math.sin(phi), Math.cos(phi), -Math.cos(lam) * Math.sin(phi)],
  ];
}
function lowWindow(o: AltitudeObject): number {
  if (!isAircraftMesh(o.mesh)) return 0;
  return o.travelS ?? (o.altM < LOW_ALT_M ? LOW_WINDOW_S : CRUISE_WINDOW_S);
}
const trackIds = new WeakMap<AltitudeObject, string>();
const trackId = (o: AltitudeObject) => {
  let id = trackIds.get(o);
  if (id === undefined) {
    id = `${isAircraftMesh(o.mesh) ? 'a' : 's'}:${o.props?.id}`;
    trackIds.set(o, id);
  }
  return id;
};
const groupIds = new WeakMap<AltitudeObject[], Set<string>>();
function idsOf(group: AltitudeObject[]): Set<string> {
  let ids = groupIds.get(group);
  if (!ids) {
    ids = new Set();
    for (const o of group) if (o.props?.id != null) ids.add(trackId(o));
    groupIds.set(group, ids);
  }
  return ids;
}
function clearSlot(buf: Float32Array, slot: number) {
  const o = slot * INSTANCE_FLOATS;
  buf.fill(0, o, o + INSTANCE_FLOATS);
  buf[o + 26] = -1;
}
const dot3 = (a: Vec3, b: Vec3) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];

function drawnUp(lng: number, lat: number, headingDeg: number, th: number, off: [number, number]): Vec3 {
  const [u, e, n] = frameAt(lng, lat);
  const ch = Math.cos(headingDeg * DEG);
  const sh = Math.sin(headingDeg * DEG);
  const c = Math.cos(th);
  const sn = Math.sin(th);
  const v: Vec3 = [0, 1, 2].map(
    (i) => u[i] * c + (n[i] * ch + e[i] * sh) * sn + n[i] * off[0] + e[i] * off[1],
  ) as Vec3;
  const len = Math.hypot(v[0], v[1], v[2]);
  return [v[0] / len, v[1] / len, v[2] / len];
}

function alongLeft(
  c: AltitudeObject['catchUp'] | number[] | undefined,
  now: number,
  speed: number,
  t0: number,
  low = 0,
): number {
  if (!c || !c[4]) return 0;
  const dur = c[5] || CATCH_UP_S;
  if (c[4] < 0 || !(speed > 0)) return c[4] * (1 - smoothstep(c[2], c[2] + dur, now));
  const a = travelTime(t0, c[2], low);
  const b = Math.max(travelTime(t0, c[2] + dur, low), a + (3 * c[4]) / speed);
  return c[4] * (1 - smoothstep(a, b, travelTime(t0, now, low)));
}
function catchUpLeft(c: AltitudeObject['catchUp'] | number[] | undefined, now: number): [number, number] {
  if (!c || (c[0] === 0 && c[1] === 0)) return [0, 0];
  if (!c[4] && (c[5] ?? 0) < 0) return [0, 0];
  const k = 1 - smoothstep(c[2], c[2] + (c[3] || CATCH_UP_S), now);
  return [c[0] * k, c[1] * k];
}

function writeInstance(out: Float32Array, o: number, obj: AltitudeObject, index: number, sun: Vec3) {
  const lam = obj.lng * DEG;
  const phi = Math.max(-85, Math.min(85, obj.lat)) * DEG;
  const up = spherePoint(obj.lng, obj.lat);
  const east: Vec3 = [Math.cos(lam), 0, -Math.sin(lam)];
  const tphi = Math.max(-90, Math.min(90, obj.lat)) * DEG;
  const north: Vec3 = [-Math.sin(lam) * Math.sin(tphi), Math.cos(tphi), -Math.cos(lam) * Math.sin(tphi)];
  const h = obj.headingDeg * DEG;
  const ch = Math.cos(h);
  const sh = Math.sin(h);
  const k = 1 + obj.altM / EARTH_RADIUS_M;
  const mUnit = 1 / (2 * Math.PI * Math.cos(phi));
  const aircraft = isAircraftMesh(obj.mesh);
  const orbit = aircraft ? { size: 1, alpha: 1 } : orbitStyle(obj.altM);
  out[o] = up[0];
  out[o + 1] = up[1];
  out[o + 2] = up[2];
  out[o + 3] = k;
  out[o + 4] = east[0];
  out[o + 5] = east[1];
  out[o + 6] = east[2];
  out[o + 7] = ch;
  out[o + 8] = north[0];
  out[o + 9] = north[1];
  out[o + 10] = north[2];
  out[o + 11] = sh;
  out[o + 12] = (obj.lng + 180) / 360;
  out[o + 13] = (1 - Math.log(Math.tan(Math.PI / 4 + phi / 2)) / Math.PI) / 2;
  out[o + 14] = mUnit;
  out[o + 15] = (obj.altM / EARTH_RADIUS_M) * mUnit;
  out[o + 16] = obj.color[0];
  out[o + 17] = obj.color[1];
  out[o + 18] = obj.color[2];
  out[o + 19] = orbit.alpha * (obj.alpha ?? 1);
  if (aircraft) {
    out[o + 20] = lowWindow(obj);
    out[o + 21] = obj.altGlide?.[0] ?? 0;
    out[o + 22] = obj.altGlide?.[1] ?? 1;
    out[o + 23] = -1;
  } else {
    const dot = (a: Vec3) => a[0] * sun[0] + a[1] * sun[1] + a[2] * sun[2];
    out[o + 20] = dot(east);
    out[o + 21] = dot(north);
    out[o + 22] = dot(up);
    out[o + 23] = obj.altGlide?.[0] ?? 0;
  }
  out[o + 24] = orbit.size * (obj.scale ?? 1);
  out[o + 25] = aircraft ? 1 : 0;
  out[o + 26] = index;
  out[o + 27] = obj.altM;
  out[o + 28] = obj.catchUp?.[0] ?? 0;
  out[o + 29] = obj.catchUp?.[1] ?? 0;
  out[o + 30] = obj.catchUp?.[2] ?? 0;
  out[o + 31] = obj.catchUp?.[3] ?? CATCH_UP_S;
  out[o + 32] = obj.speedRadS ?? 0;
  out[o + 33] = obj.baseTimeMs != null ? (obj.baseTimeMs - EPOCH_MS) / 1000 : 0;
  out[o + 34] = obj.catchUp?.[4] ?? 0;
  out[o + 35] = obj.catchUp?.[5] ?? 0;
}

type MeshGpu = {
  vao: WebGLVertexArrayObject;
  lineVao: WebGLVertexArrayObject;
  vbo: WebGLBuffer;
  inst: WebGLBuffer;
  count: number;
  instances: number;
  lod?: {
    vao: WebGLVertexArrayObject;
    vbo: WebGLBuffer;
    count: number;
    scale: number;
    flat: { vao: WebGLVertexArrayObject; vbo: WebGLBuffer; count: number };
    mid: { vao: WebGLVertexArrayObject; vbo: WebGLBuffer; count: number } | null;
  };
  near?: { inst: WebGLBuffer; full: WebGLVertexArrayObject; mid: WebGLVertexArrayObject | null; count: number; sel: number };
};

export type CullView = {
  M: ArrayLike<number>;
  F: ArrayLike<number>;
  t: number;
  W: number;
  H: number;
  eye: Vec3 | null;
  now: number;
  metresPerPx: number;
};

export function cullInstances(buf: Float32Array, view: CullView, out: Float32Array, selSlot = -1): { count: number; sel: number } {
  const { M, F, t, W, H, eye, now } = view;
  const pxPerRad = (2 * EARTH_RADIUS_M) / view.metresPerPx;
  let count = 0;
  let sel = -1;
  for (let o = 0, slot = 0; o + INSTANCE_FLOATS <= buf.length; o += INSTANCE_FLOATS, slot++) {
    if (slot !== selSlot) {
      if (buf[o + 26] < 0) continue;
      const fading = buf[o + 35] < 0 && now < buf[o + 30] - buf[o + 35] + 1;
      if (!fading) {
        const k = buf[o + 3];
        const x = buf[o] * k;
        const y = buf[o + 1] * k;
        const z = buf[o + 2] * k;
        const moved = buf[o + 32] * Math.min(900, Math.max(0, now - buf[o + 33])) + Math.abs(buf[o + 28]) + Math.abs(buf[o + 29]) + Math.abs(buf[o + 34]);
        if (eye && x * eye[0] + y * eye[1] + z * eye[2] < 0.8 - moved * 2) continue;
        const at = (r: number) => {
          const g = M[r] * x + M[4 + r] * y + M[8 + r] * z + M[12 + r];
          if (t > 0.999) return g;
          const f = F[r] * buf[o + 12] + F[4 + r] * buf[o + 13] + F[8 + r] * buf[o + 15] + F[12 + r];
          return t < 0.001 ? f : f + (g - f) * t;
        };
        const w = at(3);
        if (w <= 0) continue;
        const room = moved * pxPerRad + 100;
        if (Math.abs(at(0) / w) > 1 + (2 * room) / W || Math.abs(at(1) / w) > 1 + (2 * room) / H) continue;
      }
    } else sel = count;
    out.set(buf.subarray(o, o + INSTANCE_FLOATS), count * INSTANCE_FLOATS);
    count++;
  }
  return { count, sel };
}

export class AltitudeObjectsLayer implements CustomLayerInterface {
  readonly id = ALTITUDE_LAYER_ID;
  readonly type = 'custom' as const;
  readonly renderingMode = '3d' as const;

  private map: MaplibreMap | null = null;
  private gl: WebGL2RenderingContext | null = null;
  private modelProg: WebGLProgram | null = null;
  private lineProg: WebGLProgram | null = null;
  private modelU: Partial<Record<(typeof UNIFORMS)[number], WebGLUniformLocation | null>> = {};
  private lineU: Partial<Record<(typeof UNIFORMS)[number], WebGLUniformLocation | null>> = {};
  private meshes = new Map<AltitudeMesh, MeshGpu>();
  private endBuf: WebGLBuffer | null = null;
  private objects: AltitudeObject[] = [];
  private groups: AltitudeObject[][] = [];
  private groupCache = new WeakMap<AltitudeObject[], Map<AltitudeMesh, Float32Array>>();
  private byMesh = new Map<AltitudeMesh, Float32Array>();
  private backing = new Map<AltitudeMesh, Float32Array>();
  private hasMovers = false;
  private maxSpeed = 0;
  private visCheck: { at: number; speed: number; m: number[]; groups: AltitudeObject[][] | null } = {
    at: -Infinity,
    speed: 0,
    m: [],
    groups: null,
  };
  private groupSpeed = new WeakMap<AltitudeObject[], number>();
  private dirtyRanges = new Map<AltitudeMesh, [number, number][]>();
  private regions = new Map<
    string,
    { at: number; cap: number; base: number; slotOf: Map<string, number>; free: number[] }
  >();
  private selSlot: { kind: AltitudeMesh; slot: number } | null = null;
  private changedGroups = new Set<number>();
  private markDirty(kind: AltitudeMesh, lo: number, hi: number) {
    const r = this.dirtyRanges.get(kind);
    if (r) r.push([lo, hi]);
    else this.dirtyRanges.set(kind, [[lo, hi]]);
  }
  private motionTimer: ReturnType<typeof setTimeout> | null = null;
  private dirty = true;
  private resized = new Set<AltitudeMesh>(MESH_ORDER);
  private placed: Placed[] = [];
  private selectedPlaced: Placed | null = null;
  private nearScratch = new Float32Array(0);
  private placedGen = -1;
  private camera: Camera | null = null;
  private selected: { type: string; id: string } | null = null;
  private selIdx = -1;
  private get selShown(): boolean {
    return this.selected != null && this.selIdx >= 0;
  }
  private sun: Vec3 = [1, 0, 0];

  setObjects(objects: AltitudeObject[]) {
    this.setObjectGroups([objects]);
  }

  private reportEvery = new Map<string, number>();

  private pending: AltitudeObject[][] | null = null;
  private pendingPort: MessagePort | null = null;
  private pendingScheduled = false;

  queueObjectGroups(groups: (AltitudeObject[] | LazyGroup)[]) {
    this.pendingRaw = groups;
    this.pending = null;
    this.schedulePending();
  }

  private resolveQueued(): boolean {
    const raw = this.pendingRaw;
    if (!raw) return false;
    const lazy = raw.find((g): g is LazyGroup => typeof g === 'function' && !g.built);
    if (lazy) {
      if (lazy.step) lazy.step();
      else lazy();
      return true;
    }
    const base = this.pendingSources ?? this.sources;
    const settled = this.settled?.raw === raw ? this.settled : (this.settled = { raw, base, out: [] });
    const i = settled.out.length;
    if (i < raw.length) {
      const x = raw[i];
      const g = typeof x === 'function' ? x() : x;
      const b = settled.base[i];
      settled.out.push(b && g !== b && sameContent(g, b) ? b : g);
      if (settled.out.length < raw.length) return true;
    }
    this.pendingRaw = null;
    this.settled = null;
    this.pendingSources = settled.out;
    this.pending = null;
    return true;
  }

  private settled: {
    raw: (AltitudeObject[] | LazyGroup)[];
    base: AltitudeObject[][];
    out: AltitudeObject[][];
  } | null = null;

  private pendingRaw: (AltitudeObject[] | LazyGroup)[] | null = null;

  private sources: AltitudeObject[][] = [];
  private pendingSources: AltitudeObject[][] | null = null;

  private withLeavers(src: AltitudeObject[][]): AltitudeObject[][] {
    const now = (Date.now() - EPOCH_MS) / 1000;
    let sets: Set<string>[] | null = null;
    const kept = (id: string) => {
      sets ??= src.map(idsOf);
      for (const set of sets) if (set.has(id)) return true;
      return false;
    };
    return src.map((g, i) => {
      if (g === this.sources[i]) return this.groups[i] ?? g;
      const prev = this.groups[i];
      if (!prev?.length) return g;
      const own = idsOf(g);
      const out: AltitudeObject[] = [];
      for (const o of prev) {
        if (o.props?.id == null) continue;
        const id = trackId(o);
        if (own.has(id) || kept(id)) continue;
        if (o.leavingUntil != null) {
          if (o.leavingUntil > now) out.push(o);
          continue;
        }
        out.push({ ...o, catchUp: [0, 0, now, 0, 0, LEAVE_S], altGlide: undefined, leavingUntil: now + LEAVE_S });
      }
      if (!out.length) return g;
      this.fadeUntil = Math.max(this.fadeUntil, now + LEAVE_S);
      return g.concat(out);
    });
  }

  private schedulePending() {
    if (this.pendingScheduled) return;
    this.pendingScheduled = true;
    if (!this.pendingPort && typeof MessageChannel !== 'undefined') {
      const ch = new MessageChannel();
      ch.port1.onmessage = () => this.flushPending();
      this.pendingPort = ch.port2;
    }
    if (this.pendingPort) this.pendingPort.postMessage(0);
    else setTimeout(() => this.flushPending(), 0);
  }

  private flushPending() {
    this.pendingScheduled = false;
    if (this.resolveQueued()) {
      this.schedulePending();
      return;
    }
    const src = this.pendingSources;
    if (!src) return;
    if (!this.pending) {
      const cold = src.find((g, i) => g !== this.sources[i] && g.length > 0 && !groupIds.has(g));
      if (cold) {
        idsOf(cold);
        this.schedulePending();
        return;
      }
      this.pending = this.withLeavers(src);
      this.schedulePending();
      return;
    }
    const groups = this.pending;
    const todo = groups.find((g) => g.length > 0 && !this.groupCache.has(g));
    if (todo) {
      const p = this.catchProgress?.group === todo ? this.catchProgress : { group: todo, at: 0 };
      const kind = todo[0]?.mesh ?? '';
      if (p.at < todo.length && todo.length > CATCH_MIN) {
        const cost = this.catchMsPerObj.get(kind) ?? CATCH_START_MS_PER_OBJ;
        const cap = p.at === 0 ? CATCH_CHUNK / 2 : CATCH_CHUNK;
        const step = Math.max(CATCH_MIN, Math.min(cap, Math.floor(CATCH_BUDGET_MS / cost)));
        const t = performance.now();
        const done = Math.min(todo.length, p.at + step) - p.at;
        this.catchUp(todo, p.at, p.at + step);
        if (done >= 50) {
          const per = (performance.now() - t) / done;
          this.catchMsPerObj.set(kind, per > cost ? per : 0.9 * cost + 0.1 * per);
        }
        p.at += step;
        this.catchProgress = p;
      } else {
        this.catchProgress = null;
        this.groupData(todo, todo.length > CATCH_MIN);
      }
      this.schedulePending();
      return;
    }
    this.pending = null;
    this.pendingSources = null;
    this.applyGroups(src, groups);
  }

  setObjectGroups(groups: AltitudeObject[][]) {
    if (groups.length === this.sources.length && groups.every((g, i) => g === this.sources[i])) return;
    this.applyGroups(groups, this.withLeavers(groups));
  }

  private applyGroups(src: AltitudeObject[][], groups: AltitudeObject[][]) {
    this.sources = src;
    if (groups.length === this.groups.length && groups.every((g, i) => g === this.groups[i])) return;
    const old = this.groups;
    if (old.length !== groups.length) for (const kind of MESH_ORDER) this.resized.add(kind);
    this.changedGroups = new Set(groups.map((_, i) => i).filter((i) => groups[i] !== old[i]));
    this.groups = groups;
    this.objects = groups.length === 1 ? groups[0] : groups.flat();
    this.rebuild();
  }

  setSubsolarPoint(lng: number, lat: number) {
    this.sun = spherePoint(lng, lat);
    this.changedGroups = new Set();
    this.groups.forEach((g, i) => {
      if (g.some((o) => isSatellite(o.mesh))) {
        this.groupCache.delete(g);
        this.changedGroups.add(i);
      }
    });
    if (this.changedGroups.size) this.rebuild();
  }

  private tracks = new Map<
    string,
    {
      lng: number;
      lat: number;
      alt: number;
      h: number;
      speed: number;
      t0: number;
      low: number;
      seen: number;
      trust: number;
      c?: AltitudeObject['catchUp'];
      ag?: AltitudeObject['altGlide'];
      rej?: [number, number];
    }
  >();
  private slots = new Map<string, { kind: AltitudeMesh; o: number }>();
  private catchAcc = new WeakMap<AltitudeObject[], { gaps: number[]; leads: number[] }>();
  private catchMsPerObj = new Map<string, number>();
  private deadSlots = new Map<AltitudeMesh, number>();
  private calmGlides = new Map<string, { zoom: number; until: number; obj: AltitudeObject; group: AltitudeObject[] }>();
  private calmZoom = -1;
  private catchProgress: { group: AltitudeObject[]; at: number } | null = null;
  private fadeUntil = -Infinity;
  private feedDelay = new Map<string, number>();
  private holdImpossibleJump(o: AltitudeObject, prev: { lng: number; lat: number; alt: number; h: number; speed: number; t0: number; rej?: [number, number] } | undefined): [number, number] | undefined {
    if (!prev || o.baseTimeMs == null || !(o.speedRadS! > 0) || !(prev.speed > 0)) return undefined;
    if (!isAircraftMesh(o.mesh)) return undefined;
    if (prev.lng === o.lng && prev.lat === o.lat) return undefined;
    const dist = greatCircleM(prev.lng, prev.lat, o.lng, o.lat);
    if (dist < 50_000) return undefined;
    if (prev.rej && greatCircleM(prev.rej[0], prev.rej[1], o.lng, o.lat) < 50_000) return undefined;
    const dt = Math.abs((o.baseTimeMs - EPOCH_MS) / 1000 - prev.t0);
    const vMax = 2 * Math.max(o.speedRadS!, prev.speed) * EARTH_RADIUS_M;
    if (dist <= vMax * dt + 30_000) return undefined;
    const rejected: [number, number] = [o.lng, o.lat];
    o.lng = prev.lng;
    o.lat = prev.lat;
    o.headingDeg = prev.h;
    o.altM = prev.alt;
    o.speedRadS = prev.speed;
    o.baseTimeMs = EPOCH_MS + prev.t0 * 1000;
    return rejected;
  }

  private catchUp(group: AltitudeObject[], from = 0, to = group.length) {
    const now = (Date.now() - EPOCH_MS) / 1000;
    let acc = this.catchAcc.get(group);
    if (!acc || from === 0) {
      acc = { gaps: [], leads: [] };
      this.catchAcc.set(group, acc);
    }
    const { gaps, leads } = acc;
    const feed = String(group.find((o) => isAircraftMesh(o.mesh))?.props?.type ?? '');
    const delay = feed ? (this.feedDelay.get(feed) ?? 0) : 0;
    const reportEvery = (feed && this.reportEvery.get(feed)) || LOW_WINDOW_S;
    for (let gi = from; gi < Math.min(to, group.length); gi++) {
      const o = group[gi];
      if (o.props?.id == null || o.leavingUntil != null) continue;
      const id = trackId(o);
      if (o.altGuessed) {
        const last = this.tracks.get(id)?.alt;
        if (last != null && last > 0) o.altM = last;
      }
      const rej = this.holdImpossibleJump(o, this.tracks.get(id));
      let t0 = o.baseTimeMs != null ? (o.baseTimeMs - EPOCH_MS) / 1000 : now;
      const speed = o.speedRadS ?? 0;
      const aircraft = isAircraftMesh(o.mesh);
      const prev = this.tracks.get(id);
      if (aircraft && speed > 0 && o.baseTimeMs != null) {
        t0 = prev && prev.lng === o.lng && prev.lat === o.lat ? Math.min(t0, prev.t0) : t0 - delay;
        o.baseTimeMs = EPOCH_MS + t0 * 1000;
      }
      const slowLow =
        aircraft &&
        o.altM < SLOW_LOW_ALT_M &&
        (isHeliMesh(o.mesh) || (speed > 0 && (speed * EARTH_RADIUS_M) / KNOT_MPS < SLOW_LOW_KT));
      let trust = prev?.trust ?? (slowLow ? SLOW_LOW_TRUST : 1);
      const keptWindow =
        aircraft && speed > 0 && prev && prev.low > 0 && prev.lng === o.lng && prev.lat === o.lat ? prev.low : 0;
      const windowFor = (trust: number) =>
        keptWindow > 0
          ? keptWindow
          : o.altM < LOW_ALT_M
          ?
            Math.max(30, (Math.min(ARRIVAL_AGE_MAX_S, Math.max(0, now - t0)) + reportEvery * Math.min(1, trust / 0.6)) / 0.6)
          : Math.max(30, CRUISE_WINDOW_S * trust);
      let low = aircraft ? windowFor(trust) : 0;
      const rolling = aircraft && speed > 0 && (o.altM <= 0 || (!isHeliMesh(o.mesh) && o.altM < SKIM_ALT_M));
      if (rolling) {
        low = Math.min(low, GROUND_ROLL_S);
        if ((o.alpha ?? 1) === 1) o.alpha = ROLL_ALPHA;
      }
      if (aircraft && prev && speed <= 0 && prev.speed <= 0 && o.altM <= 0 && prev.alt <= 0) {
        const dN = (o.lat - prev.lat) * 111_200;
        const dE = (o.lng - prev.lng) * 111_200 * Math.cos(o.lat * DEG);
        if (Math.hypot(dN, dE) < PARKED_STILL_M) o.headingDeg = prev.h;
      }
      o.travelS = aircraft ? low : undefined;
      o.catchUp = undefined;
      o.altGlide = undefined;
      const drawnSlot = this.slots.get(id);
      const drawnBuf = drawnSlot && this.byMesh.get(drawnSlot.kind);
      const drawn =
        drawnSlot != null &&
        !(drawnBuf && drawnBuf[drawnSlot.o + 34] === 0 && drawnBuf[drawnSlot.o + 35] > 0);
      const same =
        drawn &&
        prev &&
        prev.lng === o.lng &&
        prev.lat === o.lat &&
        prev.h === o.headingDeg &&
        prev.speed === speed &&
        prev.alt === o.altM;
      if (same) {
        t0 = prev.t0;
        if (low > 0 && prev.low > 0) {
          low = prev.low;
          o.travelS = prev.low;
        }
        if (o.baseTimeMs != null) o.baseTimeMs = EPOCH_MS + t0 * 1000;
        o.catchUp = prev.c;
        const calmGlide = this.calmGlides.get(id);
        if (calmGlide) {
          calmGlide.obj = o;
          calmGlide.group = group;
        }
        o.altGlide = prev.ag;
      } else if (prev && drawn) {
        if (speed > 0 && isAircraftMesh(o.mesh) && t0 > prev.t0) gaps.push(t0 - prev.t0);
        let A: Vec3;
        let oldK = 1 + prev.alt / EARTH_RADIUS_M;
        const slot = this.slots.get(id);
        const buf = slot && this.byMesh.get(slot.kind);
        if (slot && buf && slot.o + INSTANCE_FLOATS <= buf.length) {
          const up: Vec3 = [0, 0, 0];
          moveInstance(buf, slot.o, now, up, [0, 0]);
          const len = Math.hypot(up[0], up[1], up[2]);
          A = [up[0] / len, up[1] / len, up[2] / len];
          oldK = drawnK(buf, slot.o, now);
        } else {
          const prevTh = travelRad(prev.speed, prev.t0, now, prev.low) + alongLeft(prev.c, now, prev.speed, prev.t0, prev.low);
          A = drawnUp(prev.lng, prev.lat, prev.h, prevTh, catchUpLeft(prev.c, now));
        }
        const aircraftObj = isAircraftMesh(o.mesh);
        const dk = oldK - (1 + o.altM / EARTH_RADIUS_M);
        if (aircraftObj && Math.abs(dk) * EARTH_RADIUS_M > 30) {
          o.altGlide = [dk, Math.min(120, Math.max(CATCH_UP_S, (1.5 * Math.abs(dk) * EARTH_RADIUS_M) / 15))];
        } else if (!aircraftObj && Math.abs(dk) * EARTH_RADIUS_M > 100) {
          o.altGlide = [dk, SAT_HEIGHT_GLIDE_S];
        }
        const [u, e, n] = frameAt(o.lng, o.lat);
        const ch = Math.cos(o.headingDeg * DEG);
        const sh = Math.sin(o.headingDeg * DEG);
        const dir: Vec3 = [n[0] * ch + e[0] * sh, n[1] * ch + e[1] * sh, n[2] * ch + e[2] * sh];
        const th = travelRad(speed, t0, now, low);
        const at = (a: number): Vec3 => {
          const v = [0, 1, 2].map((i) => u[i] * Math.cos(a) + dir[i] * Math.sin(a)) as Vec3;
          const len = Math.hypot(v[0], v[1], v[2]);
          return [v[0] / len, v[1] / len, v[2] / len];
        };
        const Bn = at(th);
        const cx = A[1] * Bn[2] - A[2] * Bn[1];
        const cy = A[2] * Bn[0] - A[0] * Bn[2];
        const cz = A[0] * Bn[1] - A[1] * Bn[0];
        const gap = Math.atan2(Math.hypot(cx, cy, cz), dot3(A, Bn));
        if (aircraftObj && speed > 0 && now - prev.t0 > 30) {
          const dt = now - prev.t0;
          const side: Vec3 = [e[0] * ch - n[0] * sh, e[1] * ch - n[1] * sh, e[2] * ch - n[2] * sh];
          const alongNow = Math.atan2(dot3(A, dir), dot3(A, u)) - th;
          const turnedDeg = Math.abs(((o.headingDeg - prev.h + 540) % 360) - 180);
          const over =
            Math.max(0, alongNow) +
            (turnedDeg > 90 ? Math.max(0, -alongNow) : 0) +
            Math.abs(Math.asin(Math.max(-1, Math.min(1, dot3(A, side)))));
          const r = Math.min(1, Math.max(0.1, (dt - over / speed) / dt));
          trust = r > trust ? 0.3 * trust + 0.7 * r : 0.5 * trust + 0.5 * r;
          if (aircraft && !rolling) {
            low = windowFor(trust);
            o.travelS = low;
          }
        }
        const sat = isSatellite(o.mesh);
        const ghostAt = (): AltitudeObject['catchUp'] => {
          const B = at(th);
          const da = dot3(A, u);
          if (da < 0.2) return [0, 0, now, 0, 0, -FADE_IN_S];
          const lam = dot3(B, u) / da;
          const v: Vec3 = [lam * A[0] - B[0], lam * A[1] - B[1], lam * A[2] - B[2]];
          const chosen = this.selected != null && String(o.props?.id) === this.selected.id;
          const start = now + (chosen ? 0 : fadeStagger(o.props?.id));
          const mpp = this.camera
            ? this.metresPerPx(o.lat, this.camera.zoom)
            : Infinity;
          const dur = (Math.hypot(...v) * EARTH_RADIUS_M) / mpp > 60 ? LONG_CROSS_FADE_S : CROSS_FADE_S;
          this.fadeUntil = Math.max(this.fadeUntil, start + dur);
          return [dot3(v, n), dot3(v, e), start, 0, 0, -dur];
        };
        const slowSat = sat && speed < SAT_MIN_RATE;
        const gapPx = this.camera
          ? (gap * EARTH_RADIUS_M) /
            (this.metresPerPx(o.lat, this.camera.zoom))
          : Infinity;
        const smallLowTurn = aircraftObj && speed > 0 && o.altM > 0 && o.altM < CRUISE_TURN_ALT_M && gapPx < SMALL_TURN_PX;
        const straight =
          aircraftObj && speed > 0 && (Math.abs(((o.headingDeg - prev.h + 540) % 360) - 180) < 20 || smallLowTurn);
        const glideMax = sat ? 150 : straight ? STRAIGHT_GLIDE_S : AIR_GLIDE_S;
        const chosenNow = this.selected != null && String(o.props?.id) === this.selected.id;
        const calmSecs =
          aircraftObj && speed > 0 && o.altM > 0 && gapPx <= CALM_MAX_PX && !chosenNow
            ? Math.max(60, gapPx / CALM_PX_S, Math.min((1.5 * gap) / speed, gapPx / CALM_MIN_PX_S))
            : Infinity;
        const calm = calmSecs <= STRAIGHT_GLIDE_S;
        if (
          gap > 0 &&
          (calm || gap < Math.max(MAX_CATCH_UP_RAD, speed * (sat ? 150 : straight ? STRAIGHT_LAG_S + 5 : 125))) &&
          dot3(A, u) > 0.2
        ) {
          let along = 0;
          let lagBeyond = 0;
          if (speed > 0 && !slowSat) {
            along = Math.atan2(dot3(A, dir), dot3(A, u)) - th;
            if (aircraft && now - prev.t0 > 30 && t0 > prev.t0) leads.push(along / speed);
            const cap = sat ? -(speed * 180) / 1.5 : -speed * (straight ? STRAIGHT_LAG_S : (AIR_GLIDE_S * LAG_EXTRA * 1.5) / 1.5);
            lagBeyond = calm ? 0 : Math.max(0, cap - along);
            along = calm ? along : Math.max(cap, along);
          }
          const B = at(th + along);
          const lam = dot3(B, u) / dot3(A, u);
          const v: Vec3 = [lam * A[0] - B[0], lam * A[1] - B[1], lam * A[2] - B[2]];
          const cN = dot3(v, n);
          const cE = dot3(v, e);
          const ref = slowSat ? SAT_GLIDE_RATE : speed > 0 ? speed : prev.speed;
          const hh = (speed > 0 ? o.headingDeg : prev.h) * DEG;
          const ahead = cN * Math.cos(hh) + cE * Math.sin(hh);
          const crossRad = Math.hypot(cN, cE);
          let crossSecs = Math.min(20, CATCH_UP_S + crossRad * 6371);
          if (ref > 0) crossSecs = Math.max(crossSecs, crossRad / ref);
          if (aircraftObj && speed > 0) crossSecs = Math.max(crossSecs, (SIDEWAYS_MIN_S_PER_RAD * crossRad) / speed);
          if (ahead > 0 && ref > 0) crossSecs = Math.max(crossSecs, (7.5 * ahead) / ref);
          if (ref <= 0 && !sat) crossSecs = Math.max(crossSecs, (1.5 * crossRad) / TAXI_RATE);
          let alongSecs =
            along > 0
              ? Math.max(CATCH_UP_S, (3 * along) / speed)
              : Math.max(CATCH_UP_S, sat ? (1.5 * -along) / Math.max(speed, 1e-9) : lagSecs(-along, speed, glideMax));
          if (sat) alongSecs = Math.max(alongSecs, SAT_SPREAD_S);
          const sidewaysSecs = crossSecs;
          const turnDeg = Math.abs(((o.headingDeg - prev.h + 540) % 360) - 180);
          const fullLeftNow = speed > 0 ? (low > 0 ? lowFull(low) : MAX_TRAVEL_S) - Math.max(0, now - t0) : 0;
          const halfSpeedSecs = ref > 0 ? (Math.max(2, aircraftObj && speed > 0 ? SIDEWAYS_MIN_S_PER_RAD : 0) * crossRad) / ref : Infinity;
          const crossPx = this.camera
            ? (crossRad * EARTH_RADIUS_M) /
              (this.metresPerPx(o.lat, this.camera.zoom))
            : Infinity;
          const cruiseTurn =
            aircraftObj &&
            (o.altM >= CRUISE_TURN_ALT_M || (speed > 0 && o.altM > 0 && crossPx < LOW_TURN_PX)) &&
            halfSpeedSecs <= (smallLowTurn ? STRAIGHT_GLIDE_S : turnDeg < 20 ? AIR_GLIDE_S : 180);
          if (cruiseTurn) crossSecs = Math.max(crossSecs, halfSpeedSecs);
          if (cruiseTurn && ref > 0) {
            const crabSecs = Math.min(AIR_GLIDE_S, (4.3 * crossRad) / ref);
            crossSecs = Math.max(crossSecs, ahead > 1e-6 ? Math.min(crabSecs, Math.max(crossSecs, fullLeftNow)) : crabSecs);
          }
          if (along < 0 && crossRad > 0) {
            const both = Math.max(
              alongSecs,
              crossSecs,
              sat ? (1.5 * Math.hypot(along, crossRad)) / speed : lagSecs(Math.hypot(along, crossRad), speed, glideMax),
            );
            alongSecs = both;
            crossSecs = both;
          }
          if (aircraftObj && speed > 0 && !rolling && low > 0 && along > 0 && turnDeg < 20 && this.camera) {
            const leadPx = (along * EARTH_RADIUS_M) / this.metresPerPx(o.lat);
            const needed = (3 * along) / speed / 0.9;
            if (leadPx < 40 && low - travelTime(t0, now, low) < needed) {
              const age = Math.max(0, now - t0);
              low = Math.min(2 * low, Math.max(age + needed + 1, age / 0.6));
              o.travelS = low;
            }
          }
          if (aircraftObj && speed > 0 && !rolling && low > 0 && gapPx < SMALL_GLIDE_PX && calm) {
            const need = Math.max(calmSecs, (SIDEWAYS_MIN_S_PER_RAD * crossRad) / speed);
            const age = Math.max(0, now - t0);
            if (0.8 * low - age < need) {
              low = Math.min(2 * low, (need + age) / 0.8 + 1);
              o.travelS = low;
            }
          }
          const fullLeft = speed > 0 ? (low > 0 ? lowFull(low) : MAX_TRAVEL_S) - Math.max(0, now - t0) : 0;
          const travelLeft =
            speed > 0
              ? (low > 0 ? lowFull(low) + lowEase(low) : MAX_TRAVEL_S + TRAVEL_EASE_S) - travelTime(t0, now, low)
              : 0;
          const leadTooLong =
            (along > 0 && (3 * along) / speed > 0.9 * travelLeft) ||
            (ahead > 1e-6 && crossSecs > Math.max(fullLeft, 0) + 0.5 * (low > 0 ? lowEase(low) : TRAVEL_EASE_S));
          if (along > 0 && crossRad > 0 && !leadTooLong && alongSecs <= Math.min(AIR_GLIDE_S, fullLeft)) {
            crossSecs = Math.max(crossSecs, alongSecs);
          }
          const stoppedLead = speed <= 0 && !sat && ahead * 6371 > 0.03;
          const lagTooFar = lagBeyond > speed * 5;
          const zoom = this.camera?.zoom ?? 0;
          const metresPerPx = this.metresPerPx(o.lat, zoom);
          const tinyPx = 3 + 13 * (1 - smoothstep(5, 7, zoom));
          const tiny =
            speed > 0 || (aircraftObj && o.altM > 500)
              ? this.camera != null && (gap * EARTH_RADIUS_M) / metresPerPx < tinyPx
              : gap * EARTH_RADIUS_M < 30;
          const calmLimit =
            along <= 0 && ahead <= 1e-6 && crossPx < 3
              ? Infinity
              : Math.max(0, fullLeft) + 0.5 * (low > 0 ? lowEase(low) : TRAVEL_EASE_S);
          const movingLeft = Math.max(0, fullLeft) + 0.5 * (low > 0 ? lowEase(low) : TRAVEL_EASE_S);
          const crabCap = Math.min(CALM_CRAB_S, Math.max(STRAIGHT_GLIDE_S, movingLeft));
          const calmD = Math.min(
            calmLimit,
            Math.max(
              Math.min(STRAIGHT_GLIDE_S, Math.max(crossSecs, calmSecs)),
              Math.min(crabCap, ref > 0 ? (4.3 * crossRad) / ref : 0),
            ),
          );
          const calmFits =
            calm &&
            !stoppedLead &&
            !(along > 0 && (3 * along) / speed > 0.9 * travelLeft) &&
            calmSecs <= calmLimit &&
            !(speed > 0 && calmD < (SIDEWAYS_MIN_S_PER_RAD * crossRad) / speed);
          const calmAlongD = along < 0 ? Math.min(STRAIGHT_GLIDE_S, Math.max(alongSecs, calmSecs)) : along ? alongSecs : 0;
          if (calmFits && !tiny) {
            this.calmGlides.set(id, { zoom, until: now + Math.max(calmD, calmAlongD), obj: o, group });
          } else this.calmGlides.delete(id);
          o.catchUp =
            calmFits && !tiny
              ? [cN, cE, now, calmD, along, calmAlongD]
              : !tiny &&
                  ((sidewaysSecs > (aircraftObj && speed > 0 ? SIDEWAYS_FIT_S : 60) && !cruiseTurn) ||
                    leadTooLong ||
                    stoppedLead ||
                    lagTooFar)
                ? ghostAt()
                : [cN, cE, now, Math.min(crossSecs, glideMax), along, along ? Math.min(alongSecs, glideMax) : 0];
        } else if (gap > 0) {
          o.catchUp = ghostAt();
        }
        if (aircraftObj && o.altM <= 0 && dk * EARTH_RADIUS_M > 150) o.catchUp = ghostAt();
        if (aircraftObj && this.camera && gap * EARTH_RADIUS_M >= 0) {
          const mpp = this.metresPerPx(o.lat, this.camera.zoom);
          const snapPx = (o.speedRadS ?? 0) > 0 ? (this.camera.zoom >= 6 ? 0.75 : 1.5) : 3;
          if (Math.hypot(gap, dk) * EARTH_RADIUS_M < snapPx * mpp) {
            o.catchUp = undefined;
            o.altGlide = undefined;
          }
        }
      } else if (this.tracks.size > 0) {
        o.catchUp = [0, 0, now, 0, 0, -FADE_IN_S];
        this.fadeUntil = Math.max(this.fadeUntil, now + FADE_IN_S);
      }
      if (o.altGlide && !o.catchUp) o.catchUp = [0, 0, now, 0, 0, 0];
      this.tracks.set(id, {
        lng: o.lng,
        lat: o.lat,
        alt: o.altM,
        h: o.headingDeg,
        speed,
        t0,
        low,
        seen: now,
        trust,
        c: o.catchUp,
        ag: o.altGlide,
        rej,
      });
    }
    if (to < group.length) return;
    this.catchAcc.delete(group);
    if (feed && leads.length >= 20) {
      leads.sort((a, b) => a - b);
      const m = leads[leads.length >> 1];
      this.feedDelay.set(feed, Math.min(90, Math.max(0, delay + 0.5 * m)));
    }
    if (gaps.length >= 10) {
      gaps.sort((a, b) => a - b);
      const p85 = Math.min(360, Math.max(30, gaps[Math.floor(gaps.length * 0.85)]));
      if (feed) this.reportEvery.set(feed, this.reportEvery.has(feed) ? 0.5 * reportEvery + 0.5 * p85 : p85);
    }
    if (this.tracks.size > 2 * Math.max(1000, this.objects.length)) {
      for (const [k, v] of this.tracks) if (now - v.seen > 900) this.tracks.delete(k);
    }
  }

  private groupData(group: AltitudeObject[], caughtUp = false): Map<AltitudeMesh, Float32Array> {
    const cached = this.groupCache.get(group);
    if (cached) return cached;
    if (!caughtUp) this.catchUp(group);
    const counts = new Map<AltitudeMesh, number>();
    for (const o of group) counts.set(o.mesh, (counts.get(o.mesh) ?? 0) + 1);
    const data = new Map<AltitudeMesh, Float32Array>();
    const fill = new Map<AltitudeMesh, number>();
    for (const [kind, n] of counts) {
      data.set(kind, new Float32Array(n * INSTANCE_FLOATS));
      fill.set(kind, 0);
    }
    group.forEach((obj, i) => {
      const at = fill.get(obj.mesh)!;
      writeInstance(data.get(obj.mesh)!, at * INSTANCE_FLOATS, obj, i, this.sun);
      fill.set(obj.mesh, at + 1);
    });
    this.groupCache.set(group, data);
    return data;
  }

  private metresPerPx(lat: number, zoom = this.camera?.zoom ?? 0): number {
    const c = this.camera;
    const t = Math.min(1, Math.max(0, c?.t ?? 0));
    const cosLat = t * Math.cos((c?.lat ?? 0) * DEG) + (1 - t) * Math.cos(lat * DEG);
    return (40_075_016 * Math.max(0.05, cosLat)) / (512 * 2 ** zoom);
  }

  private replanCalmGlides(onlyId?: string) {
    const now = (Date.now() - EPOCH_MS) / 1000;
    const zoom = this.camera?.zoom ?? 0;
    for (const [id, g] of this.calmGlides) {
      if (now >= g.until) {
        this.calmGlides.delete(id);
        continue;
      }
      if (onlyId != null ? !id.endsWith(`:${onlyId}`) && id !== onlyId : zoom < g.zoom + 1) continue;
      const o = g.obj;
      const slot = this.slots.get(id);
      const track = this.tracks.get(id);
      const buf = slot && this.byMesh.get(slot.kind);
      const c = o.catchUp;
      if (!slot || !buf || !track || !c || track.c !== c || !o.speedRadS || o.baseTimeMs == null) {
        this.calmGlides.delete(id);
        continue;
      }
      const speed = o.speedRadS;
      const t0 = (o.baseTimeMs - EPOCH_MS) / 1000;
      const low = lowWindow(o);
      const crossLeft = catchUpLeft(c, now);
      const aLeft = alongLeft(c, now, speed, t0, low);
      const crossRad = Math.hypot(crossLeft[0], crossLeft[1]);
      const alongD = aLeft < 0 ? Math.max(30, (3 * -aLeft) / speed) : aLeft > 0 ? Math.max(CATCH_UP_S, (3 * aLeft) / speed) : 0;
      const fullLeft = (low > 0 ? lowFull(low) : MAX_TRAVEL_S) - Math.max(0, now - t0);
      const moving = Math.max(0, fullLeft) + 0.5 * (low > 0 ? lowEase(low) : TRAVEL_EASE_S);
      const crabCap = Math.min(CALM_CRAB_S, Math.max(STRAIGHT_GLIDE_S, moving));
      const crossD = Math.max(30, (4.3 * crossRad) / speed);
      const fits =
        crossD <= Math.min(crabCap, Math.max(30, moving)) &&
        (aLeft >= 0 || alongD <= STRAIGHT_GLIDE_S) &&
        (aLeft <= 0 || crossD <= moving);
      if (fits) {
        o.catchUp = [crossLeft[0], crossLeft[1], now, crossD, aLeft, alongD];
        g.zoom = zoom;
        g.until = now + Math.max(crossD, aLeft < 0 ? alongD : 0);
      } else {
        this.calmGlides.delete(id);
        const th = travelRad(speed, t0, now, low);
        const A = drawnUp(o.lng, o.lat, o.headingDeg, th + aLeft, crossLeft);
        const B = drawnUp(o.lng, o.lat, o.headingDeg, th, [0, 0]);
        const [u, e, n] = frameAt(o.lng, o.lat);
        const da = dot3(A, u);
        if (da < 0.2) continue;
        const lam = dot3(B, u) / da;
        const v: Vec3 = [lam * A[0] - B[0], lam * A[1] - B[1], lam * A[2] - B[2]];
        const mpp = this.metresPerPx(o.lat, zoom);
        const dur = (Math.hypot(...v) * EARTH_RADIUS_M) / mpp > 60 ? LONG_CROSS_FADE_S : CROSS_FADE_S;
        o.catchUp = [dot3(v, n), dot3(v, e), now, 0, 0, -dur];
        this.fadeUntil = Math.max(this.fadeUntil, now + dur);
      }
      track.c = o.catchUp;
      const tmp = new Float32Array(INSTANCE_FLOATS);
      writeInstance(tmp, 0, o, 0, this.sun);
      tmp[26] = buf[slot.o + 26];
      buf.set(tmp, slot.o);
      this.markDirty(slot.kind, slot.o, slot.o + INSTANCE_FLOATS);
      this.dirty = true;
      this.groupCache.delete(g.group);
    }
    if (this.dirty) this.map?.triggerRepaint();
  }

  setSelected(sel: { type: string; id: string | number } | null | undefined) {
    const next = sel ? { type: String(sel.type), id: String(sel.id) } : null;
    if (next?.type === this.selected?.type && next?.id === this.selected?.id) return;
    this.selected = next;
    if (next) this.replanCalmGlides(next.id);
    this.selIdx = this.findSelected();
    this.selSlot = this.findSelectedSlot();
    this.placedGen = -1;
    this.map?.triggerRepaint();
  }

  private findSelectedSlot(): { kind: AltitudeMesh; slot: number } | null {
    const o = this.selIdx >= 0 ? this.objects[this.selIdx] : null;
    const at = o && this.slots.get(trackId(o));
    return at ? { kind: at.kind, slot: at.o / INSTANCE_FLOATS } : null;
  }

  private growRegion(kind: AltitudeMesh, gi: number, d: Float32Array | undefined, base: number) {
    const old = this.byMesh.get(kind)!;
    const oldTotal = old.length / INSTANCE_FLOATS;
    const n = (d?.length ?? 0) / INSTANCE_FLOATS;
    const cap = n + (n >> 2) + 16;
    const total = oldTotal + cap;
    let store = this.backing.get(kind)!;
    if (store.length < total * INSTANCE_FLOATS) {
      const bigger = new Float32Array(Math.ceil(total * 1.25) * INSTANCE_FLOATS);
      bigger.set(old);
      store = bigger;
      this.backing.set(kind, store);
    }
    const buf = store.subarray(0, total * INSTANCE_FLOATS);
    this.byMesh.set(kind, buf);
    const key = `${gi}:${kind}`;
    const prev = this.regions.get(key);
    if (prev) {
      for (const [id, slot] of prev.slotOf) if (this.slots.get(id)?.o === slot * INSTANCE_FLOATS) this.slots.delete(id);
      for (let sl = prev.at; sl < prev.at + prev.cap; sl++) clearSlot(buf, sl);
      this.deadSlots.set(kind, (this.deadSlots.get(kind) ?? 0) + prev.cap);
    }
    const r = { at: oldTotal, cap, base, slotOf: new Map<string, number>(), free: [] as number[] };
    for (let sl = oldTotal + cap - 1; sl >= oldTotal; sl--) {
      r.free.push(sl);
      clearSlot(buf, sl);
    }
    this.regions.set(key, r);
    if (d) this.fillRegion(kind, r, d, this.groups[gi], base, false);
    this.resized.add(kind);
  }

  private layoutKind(kind: AltitudeMesh, data: (Float32Array | undefined)[], bases: number[]) {
    this.deadSlots.delete(kind);
    let total = 0;
    const caps = data.map((d) => {
      const n = (d?.length ?? 0) / INSTANCE_FLOATS;
      const cap = n ? n + (n >> 2) + 16 : 0;
      total += cap;
      return cap;
    });
    let store = this.backing.get(kind);
    if (!store || store.length < total * INSTANCE_FLOATS) {
      store = new Float32Array(total * INSTANCE_FLOATS);
      this.backing.set(kind, store);
    }
    const buf = store.subarray(0, total * INSTANCE_FLOATS);
    this.byMesh.set(kind, buf);
    for (const [key, at] of this.slots) if (at.kind === kind) this.slots.delete(key);
    let at = 0;
    data.forEach((d, gi) => {
      const cap = caps[gi];
      const r = { at, cap, base: bases[gi], slotOf: new Map<string, number>(), free: [] as number[] };
      for (let s = at + cap - 1; s >= at; s--) {
        r.free.push(s);
        clearSlot(buf, s);
      }
      this.regions.set(`${gi}:${kind}`, r);
      if (d) this.fillRegion(kind, r, d, this.groups[gi], bases[gi], false);
      at += cap;
    });
    for (const key of [...this.regions.keys()]) {
      const [gi, k] = key.split(':');
      if (k === kind && Number(gi) >= data.length) this.regions.delete(key);
    }
    this.resized.add(kind);
  }

  private fillRegion(
    kind: AltitudeMesh,
    r: { at: number; cap: number; base: number; slotOf: Map<string, number>; free: number[] },
    d: Float32Array | undefined,
    group: AltitudeObject[],
    base: number,
    mark = true,
  ) {
    const buf = this.byMesh.get(kind)!;
    const next = new Map<string, number>();
    const seen = new Set<string>();
    const keys: string[] = [];
    const n = (d?.length ?? 0) / INSTANCE_FLOATS;
    for (let j = 0; j < n; j++) {
      const li = d![j * INSTANCE_FLOATS + 26];
      const obj = group[li];
      let key = obj?.props?.id != null ? trackId(obj) : `#${li}`;
      if (seen.has(key)) key += `#${li}`;
      seen.add(key);
      keys.push(key);
      const s = r.slotOf.get(key);
      if (s != null) next.set(key, s);
    }
    const freed: number[] = [];
    for (const [key, s] of r.slotOf) if (!seen.has(key)) freed.push(s);
    for (let j = 0; j < n; j++) {
      let s = next.get(keys[j]);
      if (s == null) {
        s = freed.pop() ?? r.free.pop()!;
        next.set(keys[j], s);
      }
      const o = s * INSTANCE_FLOATS;
      const src = j * INSTANCE_FLOATS;
      let differ = false;
      for (let k = 0; k < INSTANCE_FLOATS; k++) {
        if (k !== 26 && buf[o + k] !== d![src + k]) {
          differ = true;
          break;
        }
      }
      if (differ) {
        buf.set(d!.subarray(src, src + INSTANCE_FLOATS), o);
        if (mark) this.markDirty(kind, o, o + INSTANCE_FLOATS);
      }
      buf[o + 26] = d![src + 26] + base;
    }
    for (const [key, s] of r.slotOf) if (!seen.has(key) && this.slots.get(key)?.o === s * INSTANCE_FLOATS) this.slots.delete(key);
    for (const [key, s] of next) if (!key.includes('#')) this.slots.set(key, { kind, o: s * INSTANCE_FLOATS });
    for (const s of freed) {
      clearSlot(buf, s);
      r.free.push(s);
      if (mark) this.markDirty(kind, s * INSTANCE_FLOATS, (s + 1) * INSTANCE_FLOATS);
    }
    r.slotOf = next;
    r.base = base;
  }

  private findSelected(): number {
    const sel = this.selected;
    if (!sel) return -1;
    for (const prefix of ['a', 's']) {
      const at = this.slots.get(`${prefix}:${sel.id}`);
      const buf = at && this.byMesh.get(at.kind);
      const idx = buf ? buf[at!.o + 26] : -1;
      const o = idx >= 0 ? this.objects[idx] : null;
      if (o && o.leavingUntil == null && String(o.props.id ?? '') === sel.id && String(o.props.type ?? '') === sel.type)
        return idx;
    }
    return this.objects.findIndex(
      (o) => o.leavingUntil == null && String(o.props.id ?? '') === sel.id && String(o.props.type ?? '') === sel.type,
    );
  }

  private rebuild() {
    const parts = this.groups.map((g) => this.groupData(g));
    const bases: number[] = [];
    let base = 0;
    for (const g of this.groups) {
      bases.push(base);
      base += g.length;
    }
    for (const kind of MESH_ORDER) {
      const data = parts.map((p) => p.get(kind));
      const fits = data.every((d, gi) => {
        const n = (d?.length ?? 0) / INSTANCE_FLOATS;
        const r = this.regions.get(`${gi}:${kind}`);
        return n === 0 || (r != null && n <= r.cap);
      });
      const grow = (d: Float32Array | undefined, gi: number) => {
        const n = (d?.length ?? 0) / INSTANCE_FLOATS;
        const r = this.regions.get(`${gi}:${kind}`);
        return n > 0 && (r == null || n > r.cap);
      };
      const growing = fits ? [] : data.map((d, gi) => (grow(d, gi) ? gi : -1)).filter((gi) => gi >= 0);
      const growCap = growing.reduce((t, gi) => {
        const n = (data[gi]?.length ?? 0) / INSTANCE_FLOATS;
        return t + n + (n >> 2) + 16;
      }, 0);
      const total = (this.byMesh.get(kind)?.length ?? 0) / INSTANCE_FLOATS;
      const canGrow =
        !fits &&
        growing.length > 0 &&
        !this.resized.has(kind) &&
        this.byMesh.has(kind) &&
        (this.deadSlots.get(kind) ?? 0) + growing.reduce((t, gi) => t + (this.regions.get(`${gi}:${kind}`)?.cap ?? 0), 0) <
          (total + growCap) / 2;
      const fullLayout = (!fits && !canGrow) || this.resized.has(kind) || !this.byMesh.has(kind);
      if (canGrow) for (const gi of growing) this.growRegion(kind, gi, data[gi], bases[gi]);
      if (fullLayout) this.layoutKind(kind, data, bases);
      else {
        data.forEach((d, gi) => {
          const r = this.regions.get(`${gi}:${kind}`);
          if (!r || (canGrow && growing.includes(gi))) return;
          if (this.changedGroups.has(gi)) this.fillRegion(kind, r, d, this.groups[gi], bases[gi]);
          else if (r.base !== bases[gi]) {
            const buf = this.byMesh.get(kind)!;
            for (const slot of r.slotOf.values()) buf[slot * INSTANCE_FLOATS + 26] += bases[gi] - r.base;
            r.base = bases[gi];
          }
        });
      }
    }
    this.maxSpeed = 0;
    for (const g of this.groups) {
      let m = this.groupSpeed.get(g);
      if (m == null) {
        m = 0;
        for (const o of g) if ((o.speedRadS ?? 0) > m) m = o.speedRadS!;
        this.groupSpeed.set(g, m);
      }
      this.maxSpeed = Math.max(this.maxSpeed, m);
    }
    this.hasMovers = this.maxSpeed > 0;
    this.selIdx = this.findSelected();
    this.selSlot = this.findSelectedSlot();
    this.dirty = true;
    this.placedGen = -1;
    this.map?.triggerRepaint();
  }

  selectionLost(): boolean {
    const sel = this.selected;
    if (!sel || this.selIdx >= 0) return false;
    return this.objects.some((o) => String(o.props.type ?? '') === sel.type);
  }

  selectedScreenPoint(): { x: number; y: number; r: number } | null {
    if (!this.selShown) return null;
    this.updatePlaced();
    const p = this.selectedPlaced;
    return p ? { x: p.x, y: p.y, r: p.r } : null;
  }

  selectedLngLat(): [number, number] | null {
    if (!this.selected || this.selIdx < 0) return null;
    const o = this.objects[this.selIdx];
    if (!o) return null;
    const now = (Date.now() - EPOCH_MS) / 1000;
    const low = lowWindow(o);
    const th =
      o.speedRadS && o.baseTimeMs != null
        ? travelRad(o.speedRadS, (o.baseTimeMs - EPOCH_MS) / 1000, now, low) +
          alongLeft(o.catchUp, now, o.speedRadS, (o.baseTimeMs - EPOCH_MS) / 1000, low)
        : 0;
    const [x, y, z] = drawnUp(o.lng, o.lat, o.headingDeg, th, catchUpLeft(o.catchUp, now));
    return [Math.atan2(x, z) / DEG, Math.asin(Math.max(-1, Math.min(1, y))) / DEG];
  }

  pick(x: number, y: number, slop = 4, drawnOnly = false): AltitudePick | null {
    this.updatePlaced();
    let best: Placed | null = null;
    let bestD = Infinity;
    for (const p of this.placed) {
      const d = Math.hypot(p.x - x, p.y - y);
      if (d <= (drawnOnly ? Math.max(p.dr, 2) : p.r + slop) && d < bestD) {
        best = p;
        bestD = d;
      }
    }
    return best ? { props: best.obj.props, x: best.x, y: best.y } : null;
  }

  screenPointsOf(type: string): {
    points: { props: Record<string, unknown>; x: number; y: number; r: number }[];
    othersHidden: boolean;
  } {
    const points: { props: Record<string, unknown>; x: number; y: number; r: number }[] = [];
    if (!this.camera) return { points, othersHidden: false };
    for (const kind of MESH_ORDER) {
      const buf = this.byMesh.get(kind);
      if (!buf) continue;
      for (let o = 0; o < buf.length; o += INSTANCE_FLOATS) {
        const idx = buf[o + 26];
        const obj = idx < 0 ? undefined : this.objects[idx];
        if (!obj || obj.props.type !== type || obj.leavingUntil != null) continue;
        const p = this.instanceScreenPoint(kind, buf, o);
        if (p) points.push({ props: obj.props, ...p });
      }
    }
    return { points, othersHidden: !!this.selShown };
  }

  aircraftScreenPoint(id: string): { x: number; y: number; r: number } | null {
    const at = this.slots.get(`a:${id}`);
    const buf = at && this.byMesh.get(at.kind);
    if (!buf) return null;
    const idx = buf[at!.o + 26];
    const obj = idx >= 0 ? this.objects[idx] : undefined;
    if (!obj || obj.leavingUntil != null || String(obj.props.id ?? '') !== id) return null;
    const p = this.instanceScreenPoint(at!.kind, buf, at!.o);
    if (!p) return null;
    const { zoom, lat } = this.camera!;
    const px = Math.max(modelPixels(at!.kind, zoom) * buf[at!.o + 24], realAircraftPx(at!.kind, zoom, lat));
    return { x: p.x, y: p.y, r: px / 2 };
  }

  private instanceScreenPoint(
    kind: AltitudeMesh,
    buf: Float32Array,
    o: number,
  ): { x: number; y: number; r: number } | null {
    const cam = this.camera;
    if (!cam) return null;
    const { M, F, t, W, H, eye, now, zoom, wRef } = cam;
    const P: Vec3 = [0, 0, 0];
    const M2: [number, number] = [0, 0];
    moveInstance(buf, o, now, P, M2);
    const k = drawnK(buf, o, now);
    P[0] *= k;
    P[1] *= k;
    P[2] *= k;
    if (eye && hiddenByPlanet(eye, P)) return null;
    const z = flatZ(buf, o, k);
    const at = (r: number) => {
      const g = M[r] * P[0] + M[4 + r] * P[1] + M[8 + r] * P[2] + M[12 + r];
      const f = F[r] * M2[0] + F[4 + r] * M2[1] + F[8 + r] * z + F[12 + r];
      return t > 0.999 ? g : t < 0.001 ? f : f + (g - f) * t;
    };
    const w = at(3);
    if (w <= 1e-9) return null;
    const x = ((at(0) / w + 1) / 2) * W;
    const y = ((1 - at(1) / w) / 2) * H;
    if (x < -40 || y < -40 || x > W + 40 || y > H + 40) return null;
    const px = modelPixels(kind, zoom) * buf[o + 24] * Math.min(1.2, Math.max(0.7, Math.sqrt(wRef / w)));
    return { x, y, r: Math.max(px, 9) * 0.88 };
  }

  private updatePlaced() {
    const cam = this.camera;
    if (!cam || cam.gen === this.placedGen) return;
    this.placedGen = cam.gen;
    const { M, F, t, W, H, zoom, eye, wRef, now, airDepth, lat } = cam;
    const selIdx = this.selIdx;
    const selMode = this.selShown;
    const placed: Placed[] = [];
    let selectedPlaced: Placed | null = null;
    const parkedScale = 0.55 + 0.45 * smoothstep(9.5, 12.5, zoom);
    const c = [0, 0, 0, 0];
    const a = [0, 0, 0, 0];
    const P: Vec3 = [0, 0, 0];
    const M2: [number, number] = [0, 0];
    const cl = (gx: number, gy: number, gz: number, fx: number, fy: number, fz: number, w: number, out: number[]) => {
      for (let r = 0; r < 4; r++) {
        const g = M[r] * gx + M[4 + r] * gy + M[8 + r] * gz + M[12 + r] * w;
        const f = F[r] * fx + F[4 + r] * fy + F[8 + r] * fz + F[12 + r] * w;
        out[r] = t > 0.999 ? g : t < 0.001 ? f : f + (g - f) * t;
      }
    };
    const axisLen = (gx: number, gy: number, gz: number, fx: number, fy: number, fz: number) => {
      cl(gx, gy, gz, fx, fy, fz, 0, a);
      const lx = ((a[0] * c[3] - c[0] * a[3]) / (c[3] * c[3])) * W * 0.5;
      const ly = ((a[1] * c[3] - c[1] * a[3]) / (c[3] * c[3])) * H * 0.5;
      return Math.hypot(lx, ly);
    };
    for (const kind of MESH_ORDER) {
      const buf = this.byMesh.get(kind);
      if (!buf) continue;
      const base = modelPixels(kind, zoom);
      const realPx = realAircraftPx(kind, zoom, lat);
      for (let o = 0; o < buf.length; o += INSTANCE_FLOATS) {
        const idx = buf[o + 26];
        if (idx < 0) continue;
        if (this.objects[idx]?.leavingUntil != null) continue;
        const isSel = selMode && idx === selIdx;
        const aircraft = buf[o + 25] > 0.5;
        moveInstance(buf, o, now, P, M2);
        const [ux, uy, uz] = P;
        const [mx, my] = M2;
        const k = drawnK(buf, o, now);
        P[0] = ux * k;
        P[1] = uy * k;
        P[2] = uz * k;
        if (eye && hiddenByPlanet(eye, P)) continue;
        cl(P[0], P[1], P[2], mx, my, flatZ(buf, o, k), 1, c);
        if (c[3] <= 1e-9) continue;
        const sx = ((c[0] / c[3] + 1) / 2) * W;
        const sy = ((1 - c[1] / c[3]) / 2) * H;
        if (sx < -40 || sy < -40 || sx > W + 40 || sy > H + 40) continue;
        const mu = buf[o + 14];
        const ppu = Math.max(
          axisLen(buf[o + 4], buf[o + 5], buf[o + 6], mu, 0, 0),
          axisLen(buf[o + 8], buf[o + 9], buf[o + 10], 0, -mu, 0),
          axisLen(ux, uy, uz, 0, 0, mu),
        );
        if (!ppu) continue;
        const sat = Math.sqrt(wRef / c[3]);
        const depth = aircraft
          ? 1 + (Math.min(1.15, Math.max(0.75, sat)) - 1) * airDepth
          : Math.min(1.2, Math.max(0.7, sat));
        let px = base * buf[o + 24] * depth * (isSel ? 1.5 : 1);
        if (aircraft && !isSel && buf[o + 19] < 0.6) px *= parkedScale;
        if (aircraft) px = Math.max(px, realPx * depth);
        if (!aircraft) px = Math.max(px, isSel ? SEL_SAT_PX : 9);
        else if (isSel) px = Math.max(px, 20);
        const entry = { obj: this.objects[idx], x: sx, y: sy, r: Math.max(px / 2, 9), dr: px / 2, w: c[3] };
        placed.push(entry);
        if (isSel) selectedPlaced = entry;
      }
    }
    this.placed = placed;
    this.selectedPlaced = selectedPlaced;
  }

  onAdd(map: MaplibreMap, gl: WebGLRenderingContext | WebGL2RenderingContext) {
    this.map = map;
    if (!('createVertexArray' in gl)) return;
    const g = gl as WebGL2RenderingContext;
    this.gl = g;
    this.modelProg = compile(g, MODEL_VS, MODEL_FS);
    this.lineProg = compile(g, LINE_VS, LINE_FS);
    for (const name of UNIFORMS) {
      if (this.modelProg) this.modelU[name] = g.getUniformLocation(this.modelProg, name);
      if (this.lineProg) this.lineU[name] = g.getUniformLocation(this.lineProg, name);
    }
    this.endBuf = g.createBuffer();
    g.bindBuffer(g.ARRAY_BUFFER, this.endBuf);
    g.bufferData(g.ARRAY_BUFFER, new Float32Array([0, 1]), g.STATIC_DRAW);
    const bindInstances = (inst: WebGLBuffer) => {
      g.bindBuffer(g.ARRAY_BUFFER, inst);
      for (let i = 0; i < 9; i++) {
        g.enableVertexAttribArray(3 + i);
        g.vertexAttribPointer(3 + i, 4, g.FLOAT, false, INSTANCE_FLOATS * 4, i * 16);
        g.vertexAttribDivisor(3 + i, 1);
      }
    };
    const vaoOver = (vbo: WebGLBuffer, inst: WebGLBuffer) => {
      const vao = g.createVertexArray()!;
      g.bindVertexArray(vao);
      g.bindBuffer(g.ARRAY_BUFFER, vbo);
      g.enableVertexAttribArray(0);
      g.vertexAttribPointer(0, 3, g.FLOAT, false, 28, 0);
      g.enableVertexAttribArray(1);
      g.vertexAttribPointer(1, 3, g.FLOAT, false, 28, 12);
      g.enableVertexAttribArray(2);
      g.vertexAttribPointer(2, 1, g.FLOAT, false, 28, 24);
      bindInstances(inst);
      return vao;
    };
    const modelVao = (data: Float32Array, inst: WebGLBuffer) => {
      const vbo = g.createBuffer()!;
      g.bindBuffer(g.ARRAY_BUFFER, vbo);
      g.bufferData(g.ARRAY_BUFFER, data, g.STATIC_DRAW);
      return { vao: vaoOver(vbo, inst), vbo, count: data.length / 7 };
    };
    for (const kind of MESH_ORDER) {
      const data = buildMesh(kind);
      const inst = g.createBuffer()!;
      const { vao, vbo } = modelVao(data, inst);
      const lodData = isAircraftMesh(kind) ? buildLodMesh(kind) : null;
      const lod =
        lodData && isAircraftMesh(kind)
          ? {
              ...modelVao(lodData, inst),
              scale: (LOD_AREA_MATCH * footprint(data)) / footprint(lodData),
              flat: modelVao(buildLodMesh(kind, true), inst),
              mid: kind === 'heli' ? null : modelVao(buildAircraftMesh(kind, 'lite'), inst),
            }
          : undefined;
      const lineVao = g.createVertexArray()!;
      g.bindVertexArray(lineVao);
      g.bindBuffer(g.ARRAY_BUFFER, this.endBuf);
      g.enableVertexAttribArray(0);
      g.vertexAttribPointer(0, 1, g.FLOAT, false, 4, 0);
      bindInstances(inst);
      let near: MeshGpu['near'];
      if (lod) {
        const nearInst = g.createBuffer()!;
        near = { inst: nearInst, full: vaoOver(vbo, nearInst), mid: lod.mid && vaoOver(lod.mid.vbo, nearInst), count: 0, sel: -1 };
      }
      this.meshes.set(kind, { vao, lineVao, vbo, inst, count: data.length / 7, instances: 0, lod, near });
    }
    g.bindVertexArray(null);
    g.bindBuffer(g.ARRAY_BUFFER, null);
    this.dirty = true;
    this.resized = new Set(MESH_ORDER);
  }

  onRemove(_map: MaplibreMap, gl: WebGLRenderingContext | WebGL2RenderingContext) {
    const g = gl as WebGL2RenderingContext;
    if (this.motionTimer != null) clearTimeout(this.motionTimer);
    this.motionTimer = null;
    for (const m of this.meshes.values()) {
      g.deleteVertexArray(m.vao);
      g.deleteVertexArray(m.lineVao);
      g.deleteBuffer(m.vbo);
      if (m.near) {
        g.deleteBuffer(m.near.inst);
        g.deleteVertexArray(m.near.full);
        g.deleteVertexArray(m.near.mid);
      }
      if (m.lod) {
        g.deleteVertexArray(m.lod.vao);
        g.deleteBuffer(m.lod.vbo);
        g.deleteVertexArray(m.lod.flat.vao);
        g.deleteBuffer(m.lod.flat.vbo);
        if (m.lod.mid) {
          g.deleteVertexArray(m.lod.mid.vao);
          g.deleteBuffer(m.lod.mid.vbo);
        }
      }
      g.deleteBuffer(m.inst);
    }
    this.meshes.clear();
    if (this.endBuf) g.deleteBuffer(this.endBuf);
    if (this.modelProg) g.deleteProgram(this.modelProg);
    if (this.lineProg) g.deleteProgram(this.lineProg);
    this.modelProg = this.lineProg = null;
    this.placed = [];
    this.selectedPlaced = null;
    this.camera = null;
    this.map = null;
    this.gl = null;
  }

  render(_gl: WebGLRenderingContext | WebGL2RenderingContext, args: CustomRenderMethodInput) {
    const g = this.gl;
    const map = this.map;
    if (!g || !map || !this.modelProg || !this.lineProg) return;
    if (this.dirty) {
      for (const kind of MESH_ORDER) {
        const mesh = this.meshes.get(kind);
        const data = this.byMesh.get(kind);
        const range = this.dirtyRanges.get(kind);
        if (!mesh) continue;
        mesh.instances = data ? data.length / INSTANCE_FLOATS : 0;
        if (!range && !this.resized.has(kind)) continue;
        g.bindBuffer(g.ARRAY_BUFFER, mesh.inst);
        if (this.resized.has(kind) || !data) {
          g.bufferData(g.ARRAY_BUFFER, this.backing.get(kind) ?? new Float32Array(0), g.DYNAMIC_DRAW);
        } else {
          const runs = (range ?? [[0, data.length]]).slice().sort((a, b) => a[0] - b[0]);
          let cur: [number, number] | null = null;
          const flush = () => {
            if (!cur) return;
            const hi = Math.min(cur[1], data.length);
            const lo = Math.min(cur[0], hi);
            if (hi > lo) g.bufferSubData(g.ARRAY_BUFFER, lo * 4, data, lo, hi - lo);
          };
          for (const r of runs) {
            if (cur && r[0] <= cur[1] + 64 * INSTANCE_FLOATS) cur[1] = Math.max(cur[1], r[1]);
            else {
              flush();
              cur = [r[0], r[1]];
            }
          }
          flush();
        }
      }
      this.resized.clear();
      this.dirtyRanges.clear();
      g.bindBuffer(g.ARRAY_BUFFER, null);
      this.dirty = false;
    }
    if (!this.objects.length) return;

    const proj = args.defaultProjectionData;
    const t = Math.min(1, Math.max(0, proj.projectionTransition ?? 1));
    const M = Float64Array.from(proj.mainMatrix);
    const F = Float64Array.from(proj.fallbackMatrix);
    const canvas = map.getCanvas();
    const W = canvas.clientWidth;
    const H = canvas.clientHeight;
    const zoom = map.getZoom();
    let eye: Vec3 | null = null;
    if (t >= 0.001) {
      const inv = invert4(M);
      if (inv && Math.abs(inv[11]) > 1e-12) eye = [inv[8] / inv[11], inv[9] / inv[11], inv[10] / inv[11]];
    }
    const ctr = map.getCenter();
    const cu = spherePoint(ctr.lng, ctr.lat);
    const cphi = Math.max(-85, Math.min(85, ctr.lat)) * DEG;
    const cmx = (ctr.lng + 180) / 360;
    const cmy = (1 - Math.log(Math.tan(Math.PI / 4 + cphi / 2)) / Math.PI) / 2;
    const gw = M[3] * cu[0] + M[7] * cu[1] + M[11] * cu[2] + M[15];
    const fw = F[3] * cmx + F[7] * cmy + F[15];
    const wRef = Math.max(1e-6, t > 0.999 ? gw : t < 0.001 ? fw : fw + (gw - fw) * t);
    const now = (Date.now() - EPOCH_MS) / 1000;
    const airDepth = Math.min(1, Math.max(0, (map.getPitch() - 20) / 30));
    const lat = map.getCenter().lat;
    this.camera = { M, F, t, W, H, zoom, eye, wRef, now, airDepth, lat, gen: (this.camera?.gen ?? 0) + 1 };
    if (this.calmGlides.size && Math.abs(zoom - this.calmZoom) > 0.2) {
      this.calmZoom = zoom;
      this.replanCalmGlides();
    }

    const M32 = Float32Array.from(M);
    const F32 = Float32Array.from(F);
    const setCommon = (u: typeof this.modelU) => {
      g.uniformMatrix4fv(u.u_main ?? null, false, M32);
      g.uniformMatrix4fv(u.u_fallback ?? null, false, F32);
      g.uniform1f(u.u_t ?? null, t);
      g.uniform2f(u.u_viewport ?? null, W, H);
      g.uniform3f(u.u_eye ?? null, eye?.[0] ?? 0, eye?.[1] ?? 0, eye?.[2] ?? 0);
      g.uniform1f(u.u_now ?? null, now);
      g.uniform1f(u.u_occlude ?? null, eye ? 1 : 0);
      g.uniform1f(u.u_w_ref ?? null, wRef);
      g.uniform1f(u.u_sel_mode ?? null, this.selShown ? 1 : 0);
      g.uniform1f(u.u_unselected_alpha ?? null, UNSELECTED_ALPHA);
    };
    const selSlot = this.selSlot;
    const setSel = (u: typeof this.modelU, kind: AltitudeMesh) =>
      g.uniform1f(u.u_sel_index ?? null, selSlot?.kind === kind ? selSlot.slot : -1);
    const culled = zoom >= LOD_ZOOM;
    if (culled) {
      const metresPerPx = (40_075_016 * Math.max(0.05, Math.cos(lat * DEG))) / (512 * 2 ** zoom);
      const view: CullView = { M, F, t, W, H, eye, now, metresPerPx };
      for (const kind of MESH_ORDER) {
        const mesh = this.meshes.get(kind);
        const data = this.byMesh.get(kind);
        if (!mesh?.near) continue;
        mesh.near.count = 0;
        if (!mesh.instances || !data) continue;
        if (this.nearScratch.length < data.length) this.nearScratch = new Float32Array(Math.ceil(data.length * 1.25));
        const r = cullInstances(data, view, this.nearScratch, selSlot?.kind === kind ? selSlot.slot : -1);
        mesh.near.count = r.count;
        mesh.near.sel = r.sel;
        if (!r.count) continue;
        g.bindBuffer(g.ARRAY_BUFFER, mesh.near.inst);
        g.bufferData(g.ARRAY_BUFFER, this.nearScratch.subarray(0, r.count * INSTANCE_FLOATS), g.STREAM_DRAW);
      }
      g.bindBuffer(g.ARRAY_BUFFER, null);
    }
    const drawModels = (kind: AltitudeMesh, mesh: MeshGpu) => {
      const lod = isAircraftMesh(kind) && zoom < LOD_ZOOM && mesh.lod ? mesh.lod : null;
      const near = culled ? mesh.near : undefined;
      if (near && !near.count) return;
      if (near) g.uniform1f(this.modelU.u_sel_index ?? null, near.sel);
      else setSel(this.modelU, kind);
      const lodScale = lod ? 1 + (lod.scale - 1) * smoothstep(LOD_ZOOM - 1, LOD_ZOOM, zoom) : 1;
      g.uniform1f(this.modelU.u_base_px ?? null, modelPixels(kind, zoom) * lodScale);
      g.uniform1f(this.modelU.u_real_px ?? null, realAircraftPx(kind, zoom, lat));
      const mid = !lod && zoom < MID_ZOOM ? mesh.lod?.mid : null;
      const model = lod ? (zoom < FLAT_LOD_ZOOM ? lod.flat : lod) : (mid ?? mesh);
      g.bindVertexArray(near ? ((mid && near.mid) ?? near.full) : model.vao);
      g.drawArraysInstanced(g.TRIANGLES, 0, model.count, near ? near.count : mesh.instances);
    };

    g.enable(g.DEPTH_TEST);
    g.depthFunc(g.LEQUAL);
    g.depthMask(true);
    g.depthRange(0, 1);
    g.clearDepth(1);
    g.clear(g.DEPTH_BUFFER_BIT);
    g.disable(g.STENCIL_TEST);
    g.enable(g.BLEND);
    g.blendFunc(g.ONE, g.ONE_MINUS_SRC_ALPHA);

    g.useProgram(this.lineProg);
    setCommon(this.lineU);
    const pitch = map.getPitch();
    const tethers = zoom >= 4 ? Math.min(1, Math.max(0, (pitch - 15) / 20)) : 0;
    g.uniform1f(this.lineU.u_tethers ?? null, tethers);
    g.disable(g.CULL_FACE);
    for (const kind of MESH_ORDER) {
      const mesh = this.meshes.get(kind);
      if (!mesh?.instances) continue;
      setSel(this.lineU, kind);
      g.bindVertexArray(mesh.lineVao);
      g.drawArraysInstanced(g.LINES, 0, 2, mesh.instances);
    }

    g.useProgram(this.modelProg);
    setCommon(this.modelU);
    g.uniform3f(this.modelU.u_panel ?? null, PANEL_RGB[0], PANEL_RGB[1], PANEL_RGB[2]);
    g.uniform3f(this.modelU.u_sun ?? null, this.sun[0], this.sun[1], this.sun[2]);
    const aircraftAlpha = Math.min(1, Math.max(0.68, 0.68 + (zoom - 2.5) * 0.16));
    g.uniform1f(this.modelU.u_aircraft_alpha ?? null, aircraftAlpha);
    g.uniform1f(this.modelU.u_sat_alpha ?? null, 1 - 0.3 * smoothstep(6, 9, zoom));
    g.uniform1f(this.modelU.u_parked_scale ?? null, 0.55 + 0.45 * smoothstep(9.5, 12.5, zoom));
    g.uniform1f(this.modelU.u_cull ?? null, zoom >= 4 && zoom < 11 ? 0.3 : 0);
    g.uniform1f(this.modelU.u_air_depth ?? null, airDepth);
    for (const kind of MESH_ORDER) {
      const mesh = this.meshes.get(kind);
      if (!mesh?.instances) continue;
      g.depthMask(!isAircraftMesh(kind) || aircraftAlpha >= 1);
      drawModels(kind, mesh);
    }
    if ((Date.now() - EPOCH_MS) / 1000 < this.fadeUntil + 0.1) {
      g.uniform1f(this.modelU.u_ghost ?? null, 1);
      g.depthMask(false);
      for (const kind of MESH_ORDER) {
        const mesh = this.meshes.get(kind);
        if (!mesh?.instances) continue;
        drawModels(kind, mesh);
      }
      g.uniform1f(this.modelU.u_ghost ?? null, 0);
      this.map?.triggerRepaint();
    }
    g.depthMask(true);
    g.bindVertexArray(null);
    g.disable(g.DEPTH_TEST);
    this.scheduleMotionFrame();
  }

  private scheduleMotionFrame() {
    if (!this.hasMovers || this.motionTimer != null) return;
    const t = performance.now();
    const v = this.visCheck;
    const M = this.camera?.M;
    const still = !!M && v.groups === this.groups && v.m.length === M.length && v.m.every((x, i) => x === M[i]);
    if (t - v.at > (still ? 5000 : 200)) {
      this.visCheck = { at: t, speed: this.visibleMaxSpeed(), m: M ? Array.from(M) : [], groups: this.groups };
    }
    const speed = this.visCheck.speed;
    if (speed <= 0) return;
    const stepPx = (this.camera?.zoom ?? 0) >= 6 ? 1 : 1.5;
    const ms = Math.min(2000, Math.max(50, (stepPx / speed) * 1000));
    this.motionTimer = setTimeout(() => {
      this.motionTimer = null;
      this.map?.triggerRepaint();
    }, ms);
  }

  private visibleMaxSpeed(): number {
    const cam = this.camera;
    if (!cam) return 0;
    const { M, F, t, W, H, now, eye } = cam;
    const P: Vec3 = [0, 0, 0];
    const merc: [number, number] = [0, 0];
    const blend = (g: number, f: number) => (t > 0.999 ? g : t < 0.001 ? f : f + (g - f) * t);
    let best = 0;
    const V: Vec3 = [0, 0, 0];
    const c = [0, 0, 0];
    const dc = [0, 0, 0];
    const rows = [0, 1, 3];
    for (const buf of this.byMesh.values()) {
      for (let o = 0; o < buf.length; o += INSTANCE_FLOATS) {
        let sp = buf[o + 32] * travelRate(buf[o + 33], now, buf[o + 25] > 0.5 ? buf[o + 20] : 0);
        if (sp <= 1e-12) continue;
        if (this.selShown && buf[o + 26] !== this.selIdx) continue;
        const obj = this.objects[buf[o + 26]];
        if (obj?.leavingUntil != null) continue;
        const cu = obj?.catchUp;
        if (cu && !(cu[4] === 0 && (cu[5] ?? 0) < 0) && obj.baseTimeMs != null && obj.speedRadS) {
          const t0 = (obj.baseTimeMs - EPOCH_MS) / 1000;
          const low = lowWindow(obj);
          const a0 = catchUpLeft(cu, now);
          const a1 = catchUpLeft(cu, now + 1);
          sp +=
            Math.hypot(a0[0] - a1[0], a0[1] - a1[1]) +
            Math.abs(alongLeft(cu, now, obj.speedRadS, t0, low) - alongLeft(cu, now + 1, obj.speedRadS, t0, low));
        }
        moveInstance(buf, o, now, P, merc);
        const k = drawnK(buf, o, now);
        P[0] *= k;
        P[1] *= k;
        P[2] *= k;
        if (eye && hiddenByPlanet(eye, P)) continue;
        const ce = buf[o + 7];
        const se = buf[o + 11];
        const v = sp * k;
        V[0] = (buf[o + 8] * ce + buf[o + 4] * se) * v;
        V[1] = (buf[o + 9] * ce + buf[o + 5] * se) * v;
        V[2] = (buf[o + 10] * ce + buf[o + 6] * se) * v;
        const dmx = buf[o + 14] * se * sp;
        const dmy = -buf[o + 14] * ce * sp;
        const fz = flatZ(buf, o, k);
        for (let i = 0; i < 3; i++) {
          const r = rows[i];
          const g = M[r] * P[0] + M[4 + r] * P[1] + M[8 + r] * P[2] + M[12 + r];
          const f = F[r] * merc[0] + F[4 + r] * merc[1] + F[8 + r] * fz + F[12 + r];
          c[i] = blend(g, f);
          dc[i] = blend(M[r] * V[0] + M[4 + r] * V[1] + M[8 + r] * V[2], F[r] * dmx + F[4 + r] * dmy);
        }
        const cw = c[2];
        if (cw <= 1e-9) continue;
        if (Math.abs(c[0] / cw) > 1 + 80 / W || Math.abs(c[1] / cw) > 1 + 80 / H) continue;
        const px = ((dc[0] * cw - c[0] * dc[2]) / (cw * cw)) * (W / 2);
        const py = ((dc[1] * cw - c[1] * dc[2]) / (cw * cw)) * (H / 2);
        best = Math.max(best, Math.hypot(px, py));
      }
    }
    return best;
  }


}
