import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { test } from "node:test";
import { words } from "../src/color.js";
import { LANGUAGES, translator } from "../src/lang.js";

const { en } = LANGUAGES;
const sources = readdirSync(new URL("../src/", import.meta.url)).filter((f) => f.endsWith(".js"))
  .map((f) => [f, readFileSync(new URL(`../src/${f}`, import.meta.url), "utf8").replace(/^\s*\/\/.*$/gm, "").replace(/ \/\/ .*$/gm, "")]);
const holes = (text) => [...text.matchAll(/\{\w+\}/g)].map(String).sort();
const has = (key) => key in en || `${key}_other` in en;

test("all languages have the same texts with the same values", () => {
  for (const [lang, texts] of Object.entries(LANGUAGES)) {
    assert.deepEqual(Object.keys(texts).sort(), Object.keys(en).sort(), lang);
    for (const [key, text] of Object.entries(texts)) assert.deepEqual(holes(text), holes(en[key]), `${lang}: ${key}`);
  }
});

test("each text in use exists and none is left over", () => {
  const used = sources.flatMap(([, code]) => [...code.matchAll(/\bt\("(\w+)"/g)].map((m) => m[1]));
  assert.ok(used.length > 100);
  for (const key of used) assert.ok(has(key), key);
  const all = sources.map(([, code]) => code).join("\n");
  for (const key of Object.keys(en)) {
    const name = key.replace(/_(one|other)$/, "");
    assert.ok(used.includes(name) || all.includes(`"${name}"`) || key.startsWith("card_") || key === "soft_hyphens", `${key} is not in use`);
  }
});

test("no words in the code", () => {
  for (const [file, code] of sources) {
    assert.doesNotMatch(code, /[äöüß]/i, file);
    // Text between two tags, and labels that are not a translation.
    const found = [...code.matchAll(/<\/?[a-z][^<>`]*>([^<>`${}=;]*[a-z]{2}[^<>`${}=;]*)</gi)].map((m) => m[1].trim()).filter((x) => x !== "Light Studio");
    assert.deepEqual(found, [], file);
    assert.doesNotMatch(code, /(aria-label|title|placeholder|alt)="[^"$]*[a-z]/i, file);
    assert.doesNotMatch(code, /=\$\{\w+\.(de|en)\}/, file);
    assert.doesNotMatch(code, /\b(label|title|text|goText): ["`][a-z]/i, file);
  }
});

test("language of the person, English if it is not there", () => {
  assert.equal(translator("de-AT")("undo"), "Rückgängig");
  assert.equal(translator("fr")("undo"), "Undo");
  assert.equal(translator(undefined)("undo"), "Undo");
  assert.equal(translator("de")("lamps_count", { count: 1 }), "1 Lampe");
  assert.equal(translator("en")("lamps_count", { count: 3 }), "3 lamps");
  assert.equal(words({ on: true, m: "c", h: 180, s: 90, b: 40 }, translator("de")), "Türkis, 40\u00a0%");
  assert.equal(words({ on: true, m: "c", h: 180, s: 90, b: 40 }, translator("en")), "Turquoise, 40%");
});
