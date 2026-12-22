
export const HELI_MESHES = [
  'heli',
  'heliLight',
  'heliHawk',
  'heliApache',
  'heliChinook',
  'heliHeavy',
  'tiltrotor',
] as const;

export const PLANE_MESHES = [
  'plane',
  'wideTwin',
  'wideQuad',
  'jumbo',
  'superJumbo',
  'triJet',
  'rearJet',
  'turboTwin',
  'kingAir',
  'turboSingle',
  'caravan',
  'highWing',
  'lowWing',
  'lightTwin',
  'biplane',
  'glider',
  'texan',
  'bizJet',
  'lightJet',
  'visionJet',
  'fighter',
  'twinTail',
  'stealth',
  'delta',
  'jetTrainer',
  'talon',
  'warthog',
  'flyingWing',
  'swingWing',
  'stratofortress',
  'airlifter',
  'twinLifter',
  'hercules',
  'orion',
  'tanker',
  'oldQuad',
  'awacs',
  'hawkeye',
  'spyplane',
  'reaper',
  'globalHawk',
  'balloon',
  'airship',
] as const;

export type AircraftMesh = (typeof HELI_MESHES)[number] | (typeof PLANE_MESHES)[number];
export const AIRCRAFT_MESHES: readonly AircraftMesh[] = [...HELI_MESHES, ...PLANE_MESHES];

const HELI = new Set<string>(HELI_MESHES);
const AIRCRAFT = new Set<string>(AIRCRAFT_MESHES);
export const isHeliMesh = (mesh: string) => HELI.has(mesh);
export const isAircraftMesh = (mesh: string): mesh is AircraftMesh => AIRCRAFT.has(mesh);

export type AircraftShape = { mesh: AircraftMesh; size: number };

const TYPES: [RegExp, AircraftMesh, number][] = [
  [/^(V22|B609|AW60)$/, 'tiltrotor', 1.2],
  [/^(H47|CH47|H46|B234|K107)$/, 'heliChinook', 1.3],
  [/^(H64|AH64|AH1|HUCO|H1Z|TIGR|A129|MI24|MI28|KA5[02])$/, 'heliApache', 1.05],
  [/^(H60|UH60|S70|LYNX|WILD|NH90|A149|A139|A169|A189|S76|SK76)$/, 'heliHawk', 1.1],
  [/^(H53|H53S|S61|S65|S92|EH10|MI8|MI17|MI171|MI26|AS32|AS3B|EC25|H215|H225|PUMA|S64|H3|S58|KA32|K32)$/, 'heliHeavy', 1.25],
  [/^(R22|R44|R66|B06|B06T|B47\w|B505|H269|H500|H300|R300|M530|G2CA|CABR|EN28|EN48|EXE|EXEJ|EC20|EC30|AS50|AS35|H125|H130|GAZL|LAMA|ALO[23]|R480|BRB2|SCOR|GYRO|MTOS)$/, 'heliLight', 0.9],
  [/^(EC[3-7]5|AS55|AS65|A109|A119|B2[0123]\w|B4[0123]\w|BK17|B05|B105|MD52|MD60|MDHI|EXPL|H1[34567]\d|H145|UH1|HUEY|H2|ALH|DHRU|W3|H72|UH1Y|KMAX)$/, 'heli', 1],

  [/^BALL$/, 'balloon', 1],
  [/^(SHIP|ZEPP)$/, 'airship', 1.3],
  [/^(GLID|AS(1\d|2\d|3[0134]|K\d)\w?|DG\d\w{0,2}|LS\d\w?|VENT|NIMB|DISC|DUOD|ARCU|JS[1-3]|PIK2|G103|STEM|S10S|SINU|HK36|SF25|TAUR)$/, 'glider', 0.8],

  [/^(B2|B21|X47B|RQ17)$/, 'flyingWing', 1.25],
  [/^(B1|B1B|T160|TU22|T22M)$/, 'swingWing', 1.3],
  [/^(F111|SU24|TOR|F14)$/, 'swingWing', 1],
  [/^B52\w?$/, 'stratofortress', 1.45],
  [/^(F22|F35|F117|J20|J31|J35|SU57|S57|KF21)$/, 'stealth', 0.95],
  [/^(F15|F18\w?|A18|E18|MG29|MG31|MG25|SU27|SU3[0-5]|J11|J15|J16)$/, 'twinTail', 1],
  [/^(EUFI|RFAL|SB39|SB37|SB35|MIR\w|J10|VIG)$/, 'delta', 0.95],
  [/^(T38|F5|X59|F104)$/, 'talon', 0.88],
  [/^(F16|F2|F4|MRF1|JAGR|JF17|A7|A6|A4|SU25|SU7|MG21|T50|AV8B|HAR)$/, 'fighter', 0.92],
  [/^(HAWK|T45|L39|L159|L29|M346|AJET|MB39|M339|M345|S211|T2|T37|C101|AMX|K8|YK13|T33|FOUG|ME26|VAMP|MG15|MG17)$/, 'jetTrainer', 0.86],
  [/^A10$/, 'warthog', 1],
  [/^U2$/, 'spyplane', 1.1],
  [/^(Q4|RQ4|MQ4)$/, 'globalHawk', 1.1],
  [/^(Q[1259]|MQ\d|TB2|HRON|HERM|H900|DRON|UAV)$/, 'reaper', 0.95],
  [/^(E3|E3TF|E3CF|A50|E767|KJ20)$/, 'awacs', 1.3],
  [/^E2$/, 'hawkeye', 1],
  [/^(K35\w|R135|C135)$/, 'tanker', 1.25],
  [/^(B70[37]|B720|E6|E8|DC8\w?)$/, 'oldQuad', 1.25],
  [/^(C17|C5M?|A124|A225|IL76|C141|Y20|B461|B462|B463|RJ\d\d|RJ1H)$/, 'airlifter', 1.35],
  [/^(KC39|E390|C1|A148|A158|AN7[24])$/, 'twinLifter', 1.05],
  [/^(C130|C30J|L100|A400|AN12|AN22|AN70|Y8|Y9|C133|DHC7|DH7|BELF)$/, 'hercules', 1.15],
  [/^(P3|L188|IL18|IL38|T95|TU95|T114|B17|B24|B29|DC[467]\w?|CONI|C54|SHAC|LANC)$/, 'orion', 1.15],
  [/^(TEX2|T6|TEXA|PC21|PC7|PC9|TUCA|E314|T34[PT]?|KT1|G120|T28|P51|SPIT|CORS|P40|P47|HURI|ZERO|YK52|CJ6|YK18|YK3|YK11|FURY|A29|AT\d[PT]|AT5T|S2[RT]|C188)$/, 'texan', 0.78],

  [/^A38\w$/, 'superJumbo', 1.5],
  [/^(B74\w|BLCF)$/, 'jumbo', 1.42],
  [/^(A34\w|IL96|IL86)$/, 'wideQuad', 1.32],
  [/^(MD11|DC10|L101)$/, 'triJet', 1.28],
  [/^(B77\w|B78\w|A33\w|A35\w|A3ST|A30\w|A310|B76\w|KC2|KC30|KC46)$/, 'wideTwin', 1.26],
  [/^(CRJ\w|E135|E145|E45X|E35L|F70|F100|F28|B71\w|MD8\w|MD9\w|DC9\w?|T134|AJ27|B72[1-9Q]|T154|TRID|YK4[02]|IL62|VC10)$/, 'rearJet', 0.92],
  [/^(E170|E75\w|E190|E195|E29\w|SU95|BCS1)$/, 'plane', 0.92],
  [/^(B75\w|A21N|A321|B739|B39M|B3XM|P8|E737|C919)$/, 'plane', 1.06],

  [/^(AT[47]\w|DH8\w|AN2[468]|AN3[0238]|F27|F50|C295|CN35|C212|C27J|G222|D228|D328|SH3[36]|SC7|C2|CL2T|C160|J328|MU2|DHC[456]|L410|Y12|MA60|N262|BN2[PT]?|M28|TRIS|E110|DO28|P68|AC[5-9]\w|P180)$/, 'turboTwin', 0.92],
  [/^(BE20|BE30|B350|BE9[LT0]|BE10|BE99|B190|BE18|SW[234]|SF34|SB20|E120|E121|JS\d\d|G159|G73T|B25|CVLT|CVLP|PAY\w|PA31|PA42|C425|C441|F406|DC3\w?|C47|C46|STAR|C404|C402|C414|C421)$/, 'kingAir', 0.84],
  [/^(PC12|TBM\w|P46T|PA46|M600|M700|EPIC|K100|KODI|EVOT)$/, 'turboSingle', 0.8],
  [/^(C208|PC6\w?|DHC[23]\w?|DH[23]T|GA8|AN3|P750)$/, 'caravan', 0.82],
  [/^(AN2|ST75|PTS\w|PIT\w|WAC\w|UPF7|DH82|SKBO|EAGL|G164|BU33|BU31|SV4)$/, 'biplane', 0.78],

  [/^SF50$/, 'visionJet', 0.76],
  [/^(GLF\w|GL[57]T|GLEX|GA[4-8]C|G280|GALX|CL30|CL35|CL60|FA[5-9]X|FA50|F2TH|F900|FA20|E55P|E545|E550|C68A|C700|C750|C680|HA4T|H25\w|LJ60|ASTR|G150|G100|SBR\w|L29[AB]|WW24)$/, 'bizJet', 0.88],
  [/^(C25\w|C5[0-6]\w|C650|E50P|EA50|HDJT|PRM1|BE40|MU30|LJ\d\d|PC24|FA10|HF20|S550|SJ30|MS76)$/, 'lightJet', 0.8],

  [/^(BE5\w|BE6\w|BE76|BE95|PA23|PA27|PA30|PA34|PA39|PA44|PA60|AEST|C303|C310|C320|C33[567]|C340|C411|DA42|DA62|P06T|GA7|UC78)$/, 'lightTwin', 0.78],
  [/^(C1\d\d|C20[567]|T20[67]|C210|T210|P210|C72R|C77R|C82\w|C42|CC1\w|CH[67]\w|BL[178]\w?|PA1\w|PA20|PA22|J3|J5|HUSK|M[4-8]|MX7|TAYB|S108|KITF|AVID|P92|AEAR|L4|L5|O1|FOX|RANS|S6|S7|SAVG|ULAC|FDCT|CTLS|CTSW|PIAT|PIVI|DECA|A5)$/, 'highWing', 0.74],
  [/^(PA\d\d|P28\w?|P32\w|SR2\d|S22T|DA20|DA40|DV20|RV\d\d?|BE[123]\w|BT36|M20\w|AA[15]|AG5B|BE77|DA50|Z\d\d\w?|AC11|TB\d\d|TOBA|TRIN|TAMP|DR40|D140|GLAS|LNC\w|LEG2|COL[34]|ERCO|NAVI|G115|T67|P208|EV97|VL3|SIRA|BR23|A210|SLG\w|CRUZ|EXTR|E300|E200|E230|CP\d\d|MCR\w|LA4|SF26|P20\w|VEZE|LGEZ|SONX)$/, 'lowWing', 0.74],
];

const cache = new Map<string, AircraftShape>();

function byType(code: string): AircraftShape | null {
  if (!code || code === 'UNKNOWN') return null;
  const hit = cache.get(code);
  if (hit) return hit;
  const row = TYPES.find(([re]) => re.test(code));
  if (!row) return null;
  if (cache.size > 3000) cache.clear();
  const shape = { mesh: row[1], size: row[2] };
  cache.set(code, shape);
  return shape;
}

export function aircraftShape(model: unknown, icon: string, slowAndLow: boolean): AircraftShape {
  const code = String(model ?? '').trim().toUpperCase();
  const hit = byType(code);
  if (hit && (slowAndLow || !isHeliMesh(hit.mesh) || hit.mesh === 'tiltrotor')) return hit;
  if (/Heli/i.test(icon) && slowAndLow) return { mesh: /Potus/i.test(icon) ? 'heliHeavy' : 'heli', size: 1 };
  if (/Drone/i.test(icon)) return { mesh: /GLOBAL|TRITON|[RM]Q-?4/.test(code) ? 'globalHawk' : 'reaper', size: 1 };
  if (/PotusPlane/i.test(icon)) return { mesh: 'jumbo', size: 1 };
  if (/Fighter/i.test(icon)) return { mesh: 'fighter', size: 1 };
  if (/Tanker/i.test(icon)) return { mesh: 'tanker', size: 1.15 };
  if (/Recon/i.test(icon)) return { mesh: 'awacs', size: 1.15 };
  if (/Bizjet/i.test(icon)) return { mesh: 'bizJet', size: 0.88 };
  if (/Turboprop/i.test(icon)) return { mesh: 'lowWing', size: 0.78 };
  return { mesh: 'plane', size: 1 };
}

const REAL_METRES: Record<AircraftMesh, number> = {
  heli: 14, heliLight: 10, heliHawk: 13, heliApache: 12, heliChinook: 17, heliHeavy: 17, tiltrotor: 17,
  plane: 32, wideTwin: 52, wideQuad: 52, jumbo: 57, superJumbo: 60, triJet: 49, rearJet: 27, turboTwin: 23, kingAir: 14,
  turboSingle: 13, caravan: 13, highWing: 9, lowWing: 8.5, lightTwin: 10, biplane: 9, glider: 11, texan: 9.5,
  bizJet: 25, lightJet: 14, visionJet: 10, fighter: 12.5, twinTail: 15.5, stealth: 14, delta: 13, jetTrainer: 11,
  talon: 12, warthog: 15, flyingWing: 36, swingWing: 36, stratofortress: 40, airlifter: 45, twinLifter: 29, hercules: 30, orion: 31,
  tanker: 34, oldQuad: 37, awacs: 37, hawkeye: 20, spyplane: 21, reaper: 14, globalHawk: 27, balloon: 18, airship: 60,
};

export function realMetres(mesh: AircraftMesh): number {
  return REAL_METRES[mesh];
}
