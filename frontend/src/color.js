// Colors, words for light and suggestions for new lamps. No DOM in here, tested with node.

const channels = (h, s) => {
  const f = (n) => {
    const k = (n + h / 60) % 6;
    return Math.round(255 * (1 - (s / 100) * Math.max(0, Math.min(k, 4 - k, 1))));
  };
  return [f(5), f(3), f(1)];
};

export const rgb = (h, s, v = 1) =>
  `rgb(${channels(h, s).map((x) => Math.round(x * v)).join(",")})`;

export const luminance = ([h, s]) => {
  const c = channels(h, s);
  return c[0] * 0.3 + c[1] * 0.59 + c[2] * 0.11;
};

const toHs = (r, g, b) => {
  const max = Math.max(r, g, b);
  const d = max - Math.min(r, g, b);
  let h = 0;
  if (d) h = max === r ? ((g - b) / d + 6) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4;
  return [h * 60, max ? (d / max) * 100 : 0];
};

const channelsOf = (x) => [0, 2, 4].map((i) => parseInt(x.slice(i, i + 2), 16));

export const hexHs = (x) => toHs(...channelsOf(x));

// How whites look on a screen, by mired: amber, straw, cream, pure white and a touch of blue.
const WHITES = [
  [500, "f3b45d"], [465, "f5c36e"], [431, "f6ce7b"], [396, "f6da8f"], [362, "f9e3a5"], [327, "fceec1"],
  [292, "fef7d7"], [258, "fdf9e4"], [223, "fffcf3"], [195, "fffffc"], [175, "f3fbff"], [154, "ccf0fc"], [50, "a9dcfa"],
].map(([mired, hex]) => [mired, channelsOf(hex)]);

export const kelvinHs = (k) => {
  const mired = Math.max(50, Math.min(500, 1e6 / k));
  const i = Math.max(1, WHITES.findIndex(([m]) => m <= mired));
  const [[from, a], [to, b]] = [WHITES[i - 1], WHITES[i]];
  const share = (from - mired) / (from - to);
  return toHs(...a.map((x, n) => x + (b[n] - x) * share));
};

// Place of a light on the color wheel.
export const place = (l) => (l.m === "c" && l.h !== undefined ? [l.h, l.s] : kelvinHs(l.k || 2700));

// The colors along a light strip as a CSS image, end to end like the strip itself.
export const gradient = (parts) => `linear-gradient(90deg,${parts.map((p) => rgb(p.h, p.s)).join(",")})`;

const gap = (a, b) => {
  const xy = ([h, s]) => [s * Math.cos((h * Math.PI) / 180), s * Math.sin((h * Math.PI) / 180)];
  const [p, q] = [xy(a), xy(b)];
  return Math.hypot(p[0] - q[0], p[1] - q[1]);
};

export const near = (a, b) => gap(a, b) < 13;

export const mixed = (parts) => parts.some((p) => gap([p.h, p.s], [parts[0].h, parts[0].s]) > 3);

const NAMES = [
  [15, "Rot", "Red"],
  [40, "Orange", "Orange"],
  [68, "Gelb", "Yellow"],
  [160, "Grün", "Green"],
  [195, "Türkis", "Turquoise"],
  [255, "Blau", "Blue"],
  [290, "Violett", "Purple"],
  [338, "Pink", "Pink"],
  [361, "Rot", "Red"],
];

export const words = (l, de) => {
  if (!l.on) return de ? "Aus" : "Off";
  if (l.m === "s") return de ? "An" : "On";
  const white = de ? "Weiß" : "White";
  const what = l.fx
    ? `${de ? "Effekt" : "Effect"} ${l.fx}`
    : l.seg
      ? de ? "Verlauf" : "Gradient"
    : l.m === "w"
      ? l.k ? `${l.k} K` : white
      : (l.s ?? 0) < 12 ? white : NAMES.find((n) => l.h < n[0])[de ? 1 : 2];
  return l.b ? `${what}, ${Math.round(l.b)} %` : what;
};

const closestWhite = ([h, s]) => (s < 15 ? 4000 : h < 70 || h > 330 ? 2300 : 5000);

export const nearestWhite = (l) => (l.m === "c" && l.h !== undefined ? closestWhite([l.h, l.s]) : l.k || 2700);

// Whites between warm (0) and cold (1) in mired, there equal steps look equal.
export const whiteAt = (share, min, max) => {
  const at = Math.max(0, Math.min(1, share));
  return Math.round(1 / (1 / min + (1 / max - 1 / min) * at));
};
export const whitePlace = (k, min, max) => (max > min ? (1 / k - 1 / min) / (1 / max - 1 / min) : 0.5);
export const whites = (min, max) => Array.from({ length: 25 }, (_, i) => whiteAt(i / 24, min, max));

// Lights a new lamp could get in a scene: the colors of the scene, the rarest one first.
export const suggest = (lights, lamp) => {
  const lit = lights.filter((d) => d.on && d.m !== "s" && !d.fx)
    .flatMap((d) => (d.seg ? d.seg.map(({ h, s }) => ({ ...d, h, s })) : d));
  if (!lights.some((d) => d.on)) return [];
  if (!lamp.dim) return [{ on: true, m: "s" }];
  const bright = lit.filter((d) => d.b);
  const b = bright.length ? Math.round(bright.reduce((a, d) => a + d.b, 0) / bright.length) : 40;
  const found = [];
  for (const d of lit) {
    const q = place(d);
    const same = found.find((x) => near(x.q, q));
    if (same) same.n += 1;
    else found.push({ q, n: 1, k: d.m === "w" ? d.k || 2700 : 0 });
  }
  if (!found.length) found.push({ q: kelvinHs(2700), n: 1, k: 2700 });
  found.sort((x, y) => x.n - y.n);
  if (!lamp.color) {
    if (!lamp.temp) return [{ on: true, m: "w", b }];
    const whites = found.map((x) => x.k || closestWhite(x.q));
    return [...new Set(whites)].slice(0, 3).map((k) => ({ on: true, m: "w", b, k }));
  }
  return found.slice(0, 5).map((x) =>
    x.k && lamp.temp
      ? { on: true, m: "w", b, k: x.k }
      : { on: true, m: "c", b, h: x.q[0], s: x.q[1] }
  );
};

// The light behind an answer in the dialog, null leaves the lamp out of the scene.
export const answer = (lights, lamp, choice) => {
  if (choice.kind === "skip") return null;
  if (choice.kind === "off") return { on: false, m: lamp.color ? "c" : lamp.dim ? "w" : "s" };
  const options = suggest(lights, lamp);
  if (choice.kind === "own") {
    return { on: true, m: "c", h: choice.h, s: 82, b: options[0]?.b ?? 40 };
  }
  return options[choice.i] ?? { on: false, m: lamp.color ? "c" : lamp.dim ? "w" : "s" };
};

export const INTERVALS = [600, 300, 120, 60, 30, 15, 8, 4, 2];
const FADES = [0, 0.5, 1, 2, 3, 4, 6, 8, 10, 15, 20, 30, 45, 60, 90, 120, 180, 300, 600];

// Stops of the fade slider: up to the interval, there colors flow without a pause.
export const fadeStops = (interval) => [...FADES.filter((x) => x < interval), interval];

export const closest = (stops, value) =>
  stops.reduce((best, x, i) => (Math.abs(x - value) < Math.abs(stops[best] - value) ? i : best), 0);

export const duration = (s, de) => {
  const n = (x) => String(Math.round(x * 10) / 10).replace(".", de ? "," : ".");
  if (s < 120 && s !== 60) return s === 1 ? (de ? "1 Sekunde" : "1 second") : `${n(s)} ${de ? "Sekunden" : "seconds"}`;
  return s === 60 ? (de ? "1 Minute" : "1 minute") : `${n(s / 60)} ${de ? "Minuten" : "minutes"}`;
};

// Colors that go together: a few hues at fixed distances, each a little off.
const HARMONY = [[0, 28, 56], [0, 35, 180], [0, 120, 240], [0, 50, 210, 260], [0, 330, 160]];
export const randomColors = (count, random = Math.random) => {
  const start = random() * 360;
  const hues = HARMONY[Math.floor(random() * HARMONY.length)];
  const first = Math.floor(random() * hues.length);
  return Array.from({ length: count }, (_, i) => {
    const hue = start + hues[(first + i) % hues.length] + random() * 20 - 10;
    return [Math.round(((hue + 360) % 360) * 10) / 10, Math.round(65 + random() * 35)];
  });
};
