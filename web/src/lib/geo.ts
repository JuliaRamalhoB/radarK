import type { RadarStats } from "./types";

type LatLon = [number, number];

/**
 * ISO-2 → country centroid (codes mirror EUROPE_COUNTRIES in the collector).
 * "UK" is an alias of "GB": the collector can emit either.
 */
export const COUNTRY_COORDS: Record<string, LatLon> = {
  AL: [41.15, 20.17], AD: [42.55, 1.6], AT: [47.52, 14.55], BE: [50.5, 4.47],
  BA: [43.92, 17.68], BG: [42.73, 25.49], HR: [45.1, 15.2], CY: [35.13, 33.43],
  CZ: [49.82, 15.47], DK: [56.26, 9.5], EE: [58.6, 25.01], FI: [61.92, 25.75],
  FR: [46.23, 2.21], DE: [51.17, 10.45], GR: [39.07, 21.82], HU: [47.16, 19.5],
  IS: [64.96, -19.02], IE: [53.41, -8.24], IT: [41.87, 12.57], XK: [42.6, 20.9],
  LV: [56.88, 24.6], LI: [47.17, 9.56], LT: [55.17, 23.88], LU: [49.82, 6.13],
  MT: [35.94, 14.38], MD: [47.41, 28.37], ME: [42.71, 19.37], NL: [52.13, 5.29],
  MK: [41.61, 21.75], NO: [60.47, 8.47], PL: [51.92, 19.15], UA: [48.38, 31.17], PT: [39.4, -8.22],
  RO: [45.94, 24.97], RS: [44.02, 21.01], SK: [48.67, 19.7], SI: [46.15, 14.99],
  ES: [40.46, -3.75], SE: [60.13, 18.64], CH: [46.82, 8.23], GB: [55.38, -3.44],
  UK: [55.38, -3.44],
};

export const COUNTRY_NAMES_PT: Record<string, string> = {
  AL: "Albânia", AD: "Andorra", AT: "Áustria", BE: "Bélgica",
  BA: "Bósnia e Herzegovina", BG: "Bulgária", HR: "Croácia", CY: "Chipre",
  CZ: "Tchéquia", DK: "Dinamarca", EE: "Estónia", FI: "Finlândia",
  FR: "França", DE: "Alemanha", GR: "Grécia", HU: "Hungria",
  IS: "Islândia", IE: "Irlanda", IT: "Itália", XK: "Kosovo",
  LV: "Letónia", LI: "Listenstaine", LT: "Lituânia", LU: "Luxemburgo",
  MT: "Malta", MD: "Moldávia", ME: "Montenegro", NL: "Países Baixos",
  MK: "Macedónia do Norte", NO: "Noruega", PL: "Polónia", UA: "Ucrânia", PT: "Portugal",
  RO: "Roménia", RS: "Sérvia", SK: "Eslováquia", SI: "Eslovénia",
  ES: "Espanha", SE: "Suécia", CH: "Suíça", GB: "Reino Unido",
  UK: "Reino Unido",
};

/** Lowercased city name (English + local variants) → [lat, lon]. */
export const CITY_COORDS: Record<string, LatLon> = {
  london: [51.51, -0.13], manchester: [53.48, -2.24], edinburgh: [55.95, -3.19],
  glasgow: [55.86, -4.25], birmingham: [52.49, -1.89], cambridge: [52.2, 0.12],
  oxford: [51.75, -1.26], bristol: [51.45, -2.59], leeds: [53.8, -1.55],
  belfast: [54.6, -5.93], cardiff: [51.48, -3.18],
  dublin: [53.35, -6.26], cork: [51.9, -8.47], galway: [53.27, -9.05],
  paris: [48.86, 2.35], lyon: [45.76, 4.84], marseille: [43.3, 5.37],
  toulouse: [43.6, 1.44], nice: [43.7, 7.26], grenoble: [45.19, 5.72],
  lille: [50.63, 3.06], nantes: [47.22, -1.55], bordeaux: [44.84, -0.58],
  strasbourg: [48.57, 7.75], montpellier: [43.61, 3.88], "sophia antipolis": [43.62, 7.05],
  berlin: [52.52, 13.41], munich: [48.14, 11.58], münchen: [48.14, 11.58],
  muenchen: [48.14, 11.58], munchen: [48.14, 11.58], hamburg: [53.55, 9.99],
  frankfurt: [50.11, 8.68], "frankfurt am main": [50.11, 8.68], cologne: [50.94, 6.96],
  köln: [50.94, 6.96], koeln: [50.94, 6.96], stuttgart: [48.78, 9.18],
  düsseldorf: [51.23, 6.78], dusseldorf: [51.23, 6.78], dresden: [51.05, 13.74],
  leipzig: [51.34, 12.37], hannover: [52.37, 9.74], nuremberg: [49.45, 11.08],
  nürnberg: [49.45, 11.08], heidelberg: [49.4, 8.67], karlsruhe: [49.01, 8.4],
  aachen: [50.78, 6.08], darmstadt: [49.87, 8.65],
  amsterdam: [52.37, 4.9], rotterdam: [51.92, 4.48], "the hague": [52.08, 4.31],
  "den haag": [52.08, 4.31], utrecht: [52.09, 5.12], eindhoven: [51.44, 5.48],
  delft: [52.01, 4.36], leiden: [52.16, 4.49], groningen: [53.22, 6.57],
  brussels: [50.85, 4.35], bruxelles: [50.85, 4.35], brussel: [50.85, 4.35],
  antwerp: [51.22, 4.4], antwerpen: [51.22, 4.4], ghent: [51.05, 3.72],
  leuven: [50.88, 4.7], luxembourg: [49.61, 6.13],
  madrid: [40.42, -3.7], barcelona: [41.39, 2.17], valencia: [39.47, -0.38],
  seville: [37.39, -5.98], sevilla: [37.39, -5.98], bilbao: [43.26, -2.93],
  malaga: [36.72, -4.42], málaga: [36.72, -4.42], zaragoza: [41.65, -0.88],
  lisbon: [38.72, -9.14], lisboa: [38.72, -9.14], porto: [41.15, -8.61],
  oporto: [41.15, -8.61], braga: [41.55, -8.43], coimbra: [40.21, -8.43],
  faro: [37.02, -7.93], aveiro: [40.64, -8.65],
  milan: [45.46, 9.19], milano: [45.46, 9.19], rome: [41.9, 12.5], roma: [41.9, 12.5],
  turin: [45.07, 7.69], torino: [45.07, 7.69], bologna: [44.49, 11.34],
  florence: [43.77, 11.26], firenze: [43.77, 11.26], naples: [40.85, 14.27],
  napoli: [40.85, 14.27], padua: [45.41, 11.88], padova: [45.41, 11.88],
  zurich: [47.38, 8.54], zürich: [47.38, 8.54], geneva: [46.2, 6.14],
  genève: [46.2, 6.14], geneve: [46.2, 6.14], basel: [47.56, 7.59],
  lausanne: [46.52, 6.63], bern: [46.95, 7.45], zug: [47.17, 8.52],
  vienna: [48.21, 16.37], wien: [48.21, 16.37], graz: [47.07, 15.44],
  salzburg: [47.8, 13.04], linz: [48.31, 14.29], innsbruck: [47.26, 11.39],
  prague: [50.08, 14.44], praha: [50.08, 14.44], brno: [49.2, 16.61],
  warsaw: [52.23, 21.01], warszawa: [52.23, 21.01], krakow: [50.06, 19.94],
  kraków: [50.06, 19.94], cracow: [50.06, 19.94], wroclaw: [51.11, 17.04],
  wrocław: [51.11, 17.04], gdansk: [54.35, 18.65], gdańsk: [54.35, 18.65],
  poznan: [52.41, 16.93], poznań: [52.41, 16.93],
  budapest: [47.5, 19.04], bratislava: [48.15, 17.11], ljubljana: [46.06, 14.51],
  zagreb: [45.81, 15.98], belgrade: [44.79, 20.45], beograd: [44.79, 20.45],
  sofia: [42.7, 23.32], bucharest: [44.43, 26.1], bucurești: [44.43, 26.1],
  "cluj-napoca": [46.77, 23.6], cluj: [46.77, 23.6], timisoara: [45.76, 21.23],
  athens: [37.98, 23.73], athína: [37.98, 23.73], thessaloniki: [40.64, 22.94],
  nicosia: [35.19, 33.38], valletta: [35.9, 14.51], sarajevo: [43.86, 18.41],
  tirana: [41.33, 19.82], skopje: [41.99, 21.43], podgorica: [42.44, 19.26],
  chisinau: [47.01, 28.86], chișinău: [47.01, 28.86], pristina: [42.66, 21.17],
  stockholm: [59.33, 18.07], gothenburg: [57.71, 11.97], göteborg: [57.71, 11.97],
  goteborg: [57.71, 11.97], malmö: [55.6, 13.0], malmo: [55.6, 13.0],
  uppsala: [59.86, 17.64], lund: [55.7, 13.19],
  copenhagen: [55.68, 12.57], københavn: [55.68, 12.57], kobenhavn: [55.68, 12.57],
  aarhus: [56.16, 10.2], århus: [56.16, 10.2], odense: [55.4, 10.39],
  oslo: [59.91, 10.75], bergen: [60.39, 5.32], trondheim: [63.43, 10.4],
  helsinki: [60.17, 24.94], espoo: [60.21, 24.66], tampere: [61.5, 23.76],
  turku: [60.45, 22.27], oulu: [65.01, 25.47],
  reykjavik: [64.15, -21.94], reykjavík: [64.15, -21.94],
  tallinn: [59.44, 24.75], tartu: [58.38, 26.72], riga: [56.95, 24.11],
  rīga: [56.95, 24.11], vilnius: [54.69, 25.28], kaunas: [54.9, 23.9],
};

function normCity(city: string): string {
  return city.trim().toLowerCase();
}

export type Marker = { location: [number, number]; size: number };

export function toMarkers(points: RadarStats["points"]): Marker[] {
  const merged = new Map<string, { location: LatLon; count: number }>();
  for (const p of points) {
    const coord =
      (p.city ? CITY_COORDS[normCity(p.city)] : undefined) ?? COUNTRY_COORDS[p.country];
    if (!coord) continue;
    const key = coord.join(",");
    const prev = merged.get(key);
    if (prev) prev.count += p.count;
    else merged.set(key, { location: coord, count: p.count });
  }
  return [...merged.values()].map(({ location, count }) => ({
    location: [location[0], location[1]],
    // 0.02–0.05: pequenos o bastante para cidades vizinhas não virarem uma mancha só
    size: Math.min(0.05, 0.02 + 0.004 * Math.sqrt(count)),
  }));
}
