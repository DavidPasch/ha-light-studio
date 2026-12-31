import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { art } from "../src/art.js";
import { answer, closest, duration, fadeStops, hexHs, nearestWhite, suggest, whiteAt, whitePlace } from "../src/color.js";

const lamp = { color: true, temp: true, dim: true };
const red = { on: true, m: "c", h: 0, s: 100, b: 60 };
const blue = { on: true, m: "c", h: 240, s: 100, b: 20 };

test("the rarest color comes first", () => {
  const [first, second] = suggest([red, red, blue], lamp);
  assert.equal(first.h, 240);
  assert.equal(second.h, 0);
  assert.equal(first.b, 47);
});

test("lamps get only what they can show", () => {
  assert.equal(suggest([red], { temp: true, dim: true })[0].m, "w");
  assert.deepEqual(suggest([red], {}), [{ on: true, m: "s" }]);
  assert.deepEqual(suggest([{ on: false, m: "c" }], lamp), []);
});

test("answers of the dialog", () => {
  assert.equal(answer([red], lamp, { kind: "skip" }), null);
  assert.equal(answer([red], lamp, { kind: "off" }).on, false);
  assert.equal(answer([red], lamp, { kind: "own", h: 120 }).h, 120);
  assert.equal(answer([red], lamp, { kind: "color", i: 0 }).h, 0);
});

test("a fade is never longer than the interval", () => {
  assert.deepEqual(fadeStops(4), [0, 0.5, 1, 2, 3, 4]);
  assert.equal(fadeStops(600).at(-1), 600);
  assert.equal(closest([0, 1, 5], 4), 2);
});

test("durations in words", () => {
  assert.equal(duration(0.5, true), "0,5 Sekunden");
  assert.equal(duration(60, true), "1 Minute");
  assert.equal(duration(300, false), "5 minutes");
});

test("every scene has a picture", () => {
  const { presets } = JSON.parse(readFileSync(new URL("../../custom_components/light_studio/presets.json", import.meta.url)));
  for (const p of presets) assert.doesNotMatch(JSON.stringify(art(p)), /NaN|undefined/, p.id);
  assert.deepEqual(hexHs("ff0000"), [0, 100]);
});

test("whites from warm to cold", () => {
  assert.equal(whiteAt(0, 2202, 4000), 2202);
  assert.equal(whiteAt(2, 2202, 4000), 4000);
  assert.equal(whiteAt(0.5, 2000, 6000), 3000);
  assert.equal(whitePlace(3000, 2000, 6000).toFixed(3), "0.500");
  assert.equal(nearestWhite(blue), 5000);
});
