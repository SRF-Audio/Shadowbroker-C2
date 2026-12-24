export interface SantaSeason {
  year: number;
  opens: number;
  takeoff: number;
  home: number;
}

export function santaSeason(now: number): SantaSeason | null {
  const year = new Date(now).getUTCFullYear();
  const season = {
    year,
    opens: Date.UTC(year, 11, 24, 0),
    takeoff: Date.UTC(year, 11, 24, 9, 45),
    home: Date.UTC(year, 11, 25, 12),
  };
  return now >= season.opens && now < season.home ? season : null;
}
