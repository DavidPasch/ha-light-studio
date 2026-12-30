// Small drawn pictures for the scenes of the gallery, made from their colors.
import { kelvinHs, hexHs, luminance, rgb } from "./color.js";

const cache = new Map();

export const colorsOf = (p) => {
  if (p.day) return p.day.map((d) => (d.kelvin ? kelvinHs(d.kelvin) : hexHs(d.colors[0].hex)));
  return p.kelvin ? [kelvinHs(p.kelvin)] : p.colors.map((c) => hexHs(c.hex));
};

export const art = (p) => {
  if (cache.has(p.id)) return cache.get(p.id);
  let z = 7;
  for (const c of p.id) z = (z * 31 + c.charCodeAt(0)) >>> 0;
  const R = () => {
    z = (Math.imul(z, 1664525) + 1013904223) >>> 0;
    return z / 4294967296;
  };
  const cs = colorsOf(p).sort((a, b) => luminance(b) - luminance(a));
  const C = (i, v) => rgb(...cs[i % cs.length], v);
  const n = (x) => x.toFixed(1);
  const down = (...stops) => `linear-gradient(180deg,${stops.join(",")})`;

  const curve = (y, a, w) => {
    const o = R() * 6;
    let d = `M0 100L0 ${n(y)}`;
    for (let x = 0; x <= 160; x += 5) {
      d += `L${x} ${n(y + a * Math.sin(x / w + o) + a * 0.45 * Math.sin((x / w) * 2.3 + o * 2))}`;
    }
    return `${d}L160 100Z`;
  };
  const city = (y, w) => {
    let d = "M0 100";
    for (let x = 0; x < 160; ) {
      const t = y + R() * 24;
      const e = Math.min(160, x + w * (0.6 + R()));
      d += `L${n(x)} ${n(t)}L${n(e)} ${n(t)}`;
      x = e;
    }
    return `${d}L160 100Z`;
  };
  const trees = (y, w, k) => {
    let d = "M0 100";
    for (let x = -w * R(); x < 160; ) {
      const e = x + w * (0.7 + R() * 0.6);
      d += `L${n(x)} 100L${n((x + e) / 2)} ${n(y + R() * k)}L${n(e)} 100`;
      x = e - w * 0.25;
    }
    return `${d}L160 100Z`;
  };
  const dots = (k, r0, r1) => {
    let d = "";
    for (let i = 0; i < k; i++) {
      const r = r0 + R() * (r1 - r0);
      const a = `a${n(r)} ${n(r)} 0 1 0`;
      d += `M${n(R() * 160 - r)} ${n(18 + R() * 82)}${a} ${n(2 * r)} 0${a} ${n(-2 * r)} 0Z`;
    }
    return d;
  };
  const flower = (x, y, r) => {
    let d = "";
    for (let i = 0; i < 6; i++) {
      const a = (i * Math.PI) / 3 + R() * 0.2;
      const at = (b) => `${n(x + Math.cos(b) * r)} ${n(y + Math.sin(b) * r)}`;
      d += `M${n(x)} ${n(y)}Q${at(a - 0.75)} ${at(a)}Q${at(a + 0.75)} ${n(x)} ${n(y)}Z`;
    }
    return d;
  };
  const shard = () => {
    const x = R() * 150 - 20;
    const w = 14 + R() * 34;
    const s = 30 + R() * 50;
    return `M${n(x)} 100L${n(x + s)} 0L${n(x + s + w)} 0L${n(x + w)} 100Z`;
  };
  const ribbon = (x) => {
    const o = R() * 6;
    let l = "";
    let r = "";
    for (let y = -5; y <= 82; y += 6) {
      const u = x + 12 * Math.sin(y / 17 + o);
      l += `${l ? "L" : "M"}${n(u)} ${y}`;
      r = `L${n(u + 13 + y * 0.12)} ${y}${r}`;
    }
    return `${l}${r}Z`;
  };
  const stars = () => {
    let d = "";
    for (let i = 0; i < 34; i++) d += `M${n(R() * 160)} ${n(R() * 66)}h.01`;
    return d;
  };

  const a = {
    stars: "", cx: n(35 + R() * 90), cy: n(26 + R() * 22), r: 11 + Math.round(R() * 8),
    c0: C(0), c1: C(2, 0.92), c2: C(3, 0.66), c3: C(4, 0.4), bg: down(C(1, 0.72), C(0, 0.95)),
  };
  const paths = (p1, p2, p3 = "") => Object.assign(a, { p1, p2, p3 });
  switch (p.art) {
    case "h": // hills
      paths(curve(56, 8, 26), curve(69, 7, 19), curve(83, 5, 23));
      break;
    case "w": // water
      paths(curve(54, 2.6, 8), curve(68, 3.4, 10), curve(83, 4, 13));
      break;
    case "c": // city
      paths(city(34, 15), city(50, 12), city(68, 17));
      a.bg = down(C(4, 0.4), C(1, 0.95));
      break;
    case "t": // forest
      a.stars = stars();
      paths(curve(62, 5, 30), trees(38, 17, 22), trees(56, 24, 20));
      Object.assign(a, { bg: down(C(3, 0.42), C(1, 0.9)), c2: C(3, 0.5), c3: C(4, 0.28) });
      break;
    case "n": // northern lights
      a.stars = stars();
      paths(ribbon(18 + R() * 20), ribbon(66 + R() * 24), curve(82, 4, 21));
      Object.assign(a, { r: 8, cx: "132", cy: "22", c1: C(1, 0.85), c2: C(2, 0.8), c3: C(4, 0.2) });
      a.bg = down(C(4, 0.16), C(3, 0.5));
      break;
    case "f": // flowers
      paths(flower(38, 62, 44), flower(116, 44, 40), flower(88, 92, 30));
      Object.assign(a, { r: 0, c1: C(0), c2: C(2), c3: C(4, 0.85) });
      a.bg = `linear-gradient(160deg,${C(1, 0.5)},${C(3, 0.75)})`;
      break;
    case "s": // shards
      paths(shard(), shard(), shard());
      Object.assign(a, { r: 17, c1: C(1), c2: C(2, 0.9), c3: C(3, 0.8) });
      a.bg = `linear-gradient(200deg,${C(4, 0.3)},${C(3, 0.75)})`;
      break;
    default: { // a glowing disc, as bright as the scene
      const many = cs.length > 1;
      const glow = 0.18 + (p.bri / 100) * 0.62;
      paths(many ? dots(4, 7, 17) : "", many ? dots(4, 5, 12) : "");
      Object.assign(a, { cx: "80", cy: "50", r: many ? 24 : 27, c1: C(1), c2: C(2) });
      a.bg = `radial-gradient(circle at 50% 50%,${C(many ? 3 : 0, Math.min(1, glow + 0.15))},${C(3, glow * 0.35)})`;
      if (!many) a.c0 = C(0, 0.35 + (p.bri / 100) * 0.65);
    }
  }
  cache.set(p.id, a);
  return a;
};
