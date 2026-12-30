// What panel and card share: the state of the lamps, all commands and all building blocks.
import { LitElement, html, nothing } from "lit";
import { guard } from "lit/directives/guard.js";
import { live } from "lit/directives/live.js";
import { styleMap } from "lit/directives/style-map.js";
import { art, colorsOf } from "./art.js";
import {
  INTERVALS, answer, closest, duration, fadeStops, near, place, rgb, suggest, words,
} from "./color.js";
import { loadGallery, subscribe } from "./store.js";
import { styles } from "./styles.js";

export const HOME = "home";
const NONE = "none";
const COLOR = ["hs", "xy", "rgb", "rgbw", "rgbww"];
const PLAIN = ["off", "none", "solid", "no effect"];
const BRANDS = { hue: "Hue", wled: "WLED", mqtt: "MQTT", zha: "Zigbee", matter: "Matter", tuya: "Tuya", deconz: "deCONZ", esphome: "ESPHome", tradfri: "IKEA", dirigera_platform: "IKEA" };
const RAINBOW = "conic-gradient(#ff5f5f,#ffd35a,#5fe08c,#5f9bff,#d05fff,#ff5f5f)";

// Break long German names where a syllable ends.
const SOFT = "Sonnen-untergang Tropen-dämmerung Winter-schönheit Winter-sonnenwende Scharlach-roter Majestät-ischer Mittsommer-sonne Bernstein-blüte Herbst-rotkehlchen Smaragd-flattern Smaragd-insel Mitternachts-express Schnee-bedeckt Frühlings-blüten Sonntag-morgen November-nebel Fliegen-pilz Sommer-frische Wald-abenteuer Orangen-felder Geister-stunde Rubin-romanze Schleier-kraut Nuss-knacker Glitzer-schnee Konzen-trieren Sonnen-strahl"
  .split(" ").map((x) => [x.replace("-", ""), x.replace("-", "\u00ad")]);
const breakable = (n) => SOFT.reduce((a, [word, split]) => a.replace(word, split), n);

const icon = (d, size = 24) =>
  html`<svg aria-hidden="true" width=${size} height=${size} viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d=${d}></path></svg>`;
export { icon };

export class LichtstudioBase extends LitElement {
  static styles = styles;
  static properties = {
    hass: { attribute: false },
    room: { state: true },
    view: { state: true },
    gallery: { state: true },
    problem: { state: true },
    sel: { state: true },
    dlg: { state: true },
    q: { state: true },
    cat: { state: true },
    editing: { state: true },
    toast: { state: true },
    tick: { state: true },
  };

  constructor() {
    super();
    this.sel = [];
    this.q = "";
    this.cat = "";
    this.editing = false;
    this.held = new Map(); // what was just set and is not yet reported back
    this.sending = new Map();
    this.pace = {};
  }

  // --- life cycle ---

  connectedCallback() {
    super.connectedCallback();
    this.#connect();
  }

  disconnectedCallback() {
    super.disconnectedCallback();
    this.stopView?.();
    this.stopView = undefined;
    clearTimeout(this.toastTimer);
    clearTimeout(this.heldTimer);
  }

  #connect() {
    if (this.stopView || !this.hass?.connection || !this.isConnected) return;
    this.stopView = subscribe(this.hass.connection, (view, err) => {
      if (view) this.view = view;
      this.problem = err;
    });
    loadGallery().then((g) => { this.gallery = g; }, (err) => { this.problem = err; });
  }

  shouldUpdate(changed) {
    if (changed.size > 1 || !changed.has("hass") || !this.view) return true;
    // Home Assistant hands over a new object with every state of the house.
    const old = changed.get("hass");
    return (
      !old ||
      old.areas !== this.hass.areas ||
      old.language !== this.hass.language ||
      old.themes !== this.hass.themes ||
      this.dlg?.kind === "pick" ||
      this.view.lamps.some((l) => old.states[l.id] !== this.hass.states[l.id])
    );
  }

  willUpdate(changed) {
    if (changed.has("hass")) {
      this.#connect();
      if (this.hass && this.themes !== this.hass.themes) {
        this.themes = this.hass.themes;
        // Themes apply their variables in the same moment, read them just after.
        setTimeout(() => this.#contrast(), 60);
      }
    }
    if (this.view && !this.roomIds().includes(this.room)) {
      this.room = this.firstRoom();
      this.sel = [];
    }
    if (this.view && !this.sel.some((id) => this.here().some((l) => l.id === id))) {
      const first = this.here().find((l) => l.color && l.on) ?? this.here().find((l) => !l.gone);
      this.sel = first ? [first.id] : [];
    }
  }

  updated(changed) {
    if (changed.has("dlg") && this.dlg) {
      const dialog = this.renderRoot.querySelector("dialog");
      if (dialog && !dialog.open) dialog.showModal();
    }
  }

  // Dark or light writing on the main color, whichever is easier to read in this theme.
  #contrast() {
    this.style.colorScheme = this.hass.themes?.darkMode ? "dark" : "light";
    const pen = document.createElement("canvas").getContext("2d");
    pen.fillStyle = getComputedStyle(this).getPropertyValue("--primary-color").trim() || "#03a9f4";
    pen.fillRect(0, 0, 1, 1);
    const [r, g, b] = [...pen.getImageData(0, 0, 1, 1).data].map((v) => (v / 255) ** 2.2);
    this.style.setProperty("--on-accent", 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.3 ? "#1c1c1e" : "#fff");
  }

  // --- words ---

  get de() {
    return (this.hass?.locale?.language ?? this.hass?.language ?? "en").startsWith("de");
  }

  T(de, en) {
    return this.de ? de : en;
  }

  roomName(id) {
    if (id === HOME) return this.T("Ganzes Haus", "Whole home");
    if (id === NONE) return this.T("Ohne Raum", "No room");
    return this.hass.areas?.[id]?.name ?? id;
  }

  brand(id) {
    const platform = this.hass.entities?.[id]?.platform ?? "";
    if (BRANDS[platform]) return BRANDS[platform];
    const words_ = platform.replace(/_/g, " ");
    return words_.charAt(0).toUpperCase() + words_.slice(1) || id.split(".")[0];
  }

  // --- lamps ---

  // The light of an entity in the form that scenes store, plus what the lamp can do.
  read(id, conf = {}) {
    const s = this.hass.states[id];
    const a = s?.attributes ?? {};
    const modes = a.supported_color_modes ?? [];
    const l = {
      id,
      name: conf.name || a.friendly_name || id,
      room: conf.room,
      soft: conf.soft,
      gone: !s || s.state === "unavailable" || s.state === "unknown",
      on: s?.state === "on",
      color: modes.some((m) => COLOR.includes(m)),
      temp: modes.includes("color_temp"),
      dim: modes.some((m) => m !== "onoff" && m !== "unknown"),
      fades: !!(a.supported_features & 32),
      effects: a.effect_list ?? [],
      minK: a.min_color_temp_kelvin ?? 2000,
      maxK: a.max_color_temp_kelvin ?? 6500,
    };
    l.m = !l.dim ? "s" : COLOR.includes(a.color_mode) || (l.color && !l.temp) ? "c" : "w";
    if (a.brightness) l.b = Math.max(1, a.brightness / 2.55);
    if (l.m === "c" && a.hs_color) [l.h, l.s] = a.hs_color;
    if (l.m === "w" && a.color_temp_kelvin) l.k = a.color_temp_kelvin;
    if (a.effect && !PLAIN.includes(String(a.effect).toLowerCase())) l.fx = a.effect;
    const held = this.held.get(id);
    return held && held.until > Date.now() ? { ...l, ...held.light } : l;
  }

  get lamps() {
    return this.view.lamps.map((conf) => this.read(conf.id, conf));
  }

  lampsIn(room) {
    return room === HOME ? this.lamps : this.lamps.filter((l) => l.room === room);
  }

  here() {
    return this.lampsIn(this.room);
  }

  roomIds() {
    const used = new Set(this.view.lamps.map((l) => l.room));
    const areas = Object.keys(this.hass.areas ?? {}).filter((id) => used.has(id));
    return [...areas, ...(used.has(NONE) ? [NONE] : []), HOME];
  }

  firstRoom() {
    return this.roomIds()[0];
  }

  paint(l) {
    if (!l.on || l.gone) return "var(--disabled-text-color, #888)";
    if (l.fx) return RAINBOW;
    return rgb(...place(l));
  }

  // --- commands ---

  async send(type, data = {}) {
    try {
      return await this.hass.connection.sendMessagePromise({ type: `lichtstudio/${type}`, ...data });
    } catch (err) {
      this.say(err.message || this.T("Das hat nicht geklappt.", "That did not work."));
      return undefined;
    }
  }

  say(text, undo) {
    clearTimeout(this.toastTimer);
    this.toast = { text, undo };
    this.toastTimer = setTimeout(() => { this.toast = undefined; }, 9000);
  }

  // Show a change at once, until the lamp reports it.
  hold(id, light) {
    const until = Date.now() + 2500;
    this.held.set(id, { light: { ...this.held.get(id)?.light, ...light }, until });
    clearTimeout(this.heldTimer);
    this.heldTimer = setTimeout(() => {
      this.held.clear();
      this.tick = until;
    }, 2550);
    this.tick = until + Math.random();
  }

  // One command per lamp and moment, however fast a finger moves; the last one always counts.
  light(id, light, data) {
    this.hold(id, light);
    const [domain] = id.split(".");
    const job = this.sending.get(id) ?? { data: {} };
    const service = light.on === false ? "turn_off" : "turn_on";
    job.data = service === "turn_off" ? {} : { ...this.#compatible(job.data, data) };
    job.go = () => {
      job.timer = undefined;
      job.sent = Date.now();
      const next = job.data;
      job.data = {};
      this.hass.callService(domain, service, domain === "light" ? next : {}, { entity_id: id })
        .catch(() => { this.held.delete(id); });
    };
    this.sending.set(id, job);
    clearTimeout(job.timer);
    const gap = Math.max(200, this.sending.size * 60);
    job.timer = setTimeout(job.go, Math.max(0, (job.sent ?? 0) + gap - Date.now()));
  }

  #compatible(old, data) {
    const next = { ...old };
    if (data.hs_color || data.color_temp_kelvin) {
      delete next.hs_color;
      delete next.color_temp_kelvin;
    }
    return { ...next, ...data };
  }

  setOn(lamps, on) {
    lamps.filter((l) => !l.gone).forEach((l) => this.light(l.id, { on }, {}));
  }

  setBri(l, b) {
    if (!l.dim || l.gone) return;
    const value = Math.max(1, Math.min(100, b));
    this.light(l.id, { on: true, b: value }, { brightness: Math.max(1, Math.round(value * 2.55)) });
  }

  setColor(ids, h, s) {
    const hue = ((h % 360) + 360) % 360;
    const sat = Math.max(0, Math.min(100, s));
    for (const l of this.here().filter((x) => ids.includes(x.id) && x.color && !x.gone)) {
      const data = { hs_color: [Math.round(hue * 10) / 10, Math.round(sat * 10) / 10] };
      const plain = l.fx && l.effects.find((e) => PLAIN.includes(e.toLowerCase()));
      if (plain) data.effect = plain;
      this.light(l.id, { on: true, m: "c", h: hue, s: sat, fx: undefined }, data);
    }
  }

  setWhite(l, k) {
    if (!l.temp || l.gone) return;
    const kelvin = Math.max(l.minK, Math.min(l.maxK, k));
    this.light(l.id, { on: true, m: "w", k: kelvin, fx: undefined }, { color_temp_kelvin: kelvin });
  }

  goRoom(id) {
    this.room = id;
    this.sel = [];
  }

  scenesOf(room) {
    return this.view.scenes.filter((s) => s.room === room);
  }

  get active() {
    return this.view.active[this.room];
  }

  async change(type, data, text) {
    const result = await this.send(type, data);
    if (result === undefined) return;
    this.dlg = undefined;
    this.say(text, result?.undo);
  }

  // --- building blocks ---

  slider({ label, value, min = 1, max = 100, step = 1, fill, text, disabled, set }) {
    return html`<input type="range" aria-label=${label} aria-valuetext=${text ?? nothing} min=${min} max=${max} step=${step}
      .value=${live(String(value))} ?disabled=${disabled} style=${styleMap({ "--t": fill })}
      @input=${(e) => set(+e.target.value)}>`;
  }

  track(percent, color = "var(--accent)") {
    return `linear-gradient(90deg,${color} ${percent}%,var(--track) ${percent}%)`;
  }

  roomHead(tag = "h1") {
    const all = this.here();
    const there = all.filter((l) => !l.gone);
    const on = there.filter((l) => l.on);
    const dim = on.filter((l) => l.dim && l.b);
    const bri = dim.length ? Math.max(1, Math.round(dim.reduce((a, l) => a + l.b, 0) / dim.length)) : 0;
    const lost = all.length - there.length;
    const info = this.T(`${on.length} von ${there.length} Lampen an`, `${on.length} of ${there.length} lamps on`) +
      (lost ? this.T(`, ${lost} nicht erreichbar`, `, ${lost} unreachable`) : "");
    const name = this.roomName(this.room);
    return html`<div class="head">
      <div class="grow" style="flex-basis: 170px">
        ${tag === "h1" ? html`<h1>${name}</h1>` : html`<h2>${name}</h2>`}
        <div class="muted" style="margin-top: 4px">${info}</div>
      </div>
      <button class="pill" @click=${() => this.setOn(there, !on.length)}>
        ${on.length ? this.T("Alles aus", "All off") : this.T("Alles an", "All on")}</button>
      <label class="line" style="flex: 1 1 280px">
        <span>${this.T("Helligkeit", "Brightness")}</span>
        ${this.slider({
          label: this.T("Helligkeit im Raum", "Brightness of the room"), value: bri || 1, disabled: !dim.length,
          fill: this.track(bri), set: (v) => dim.forEach((l) => this.setBri(l, (l.b * v) / bri)),
        })}
        <span class="num">${bri ? `${bri} %` : this.T("Aus", "Off")}</span>
      </label>
    </div>`;
  }

  // --- color wheel and chosen lamp ---

  wheel() {
    const lit = this.here().filter((l) => l.on && !l.gone && l.color && !l.fx);
    const chosen = lit.filter((l) => this.sel.includes(l.id));
    const groups = chosen.length ? [{ lamps: chosen, sel: true }] : [];
    for (const l of lit.filter((x) => !this.sel.includes(x.id))) {
      const same = groups.find((g) => !g.sel && near(place(g.lamps[0]), place(l)));
      if (same) same.lamps.push(l);
      else groups.push({ lamps: [l] });
    }
    const move = (e) => {
      if (!this.drag) return;
      const box = this.renderRoot.querySelector(".wheel").getBoundingClientRect();
      const x = (e.clientX - box.left) / box.width - 0.5;
      const y = (e.clientY - box.top) / box.height - 0.5;
      this.setColor(this.drag, (Math.atan2(x, -y) * 180) / Math.PI, (Math.hypot(x, y) / 0.45) * 100);
    };
    const down = (e) => {
      const pin = e.target.closest(".pin");
      const ids = pin
        ? pin.dataset.ids.split(" ")
        : this.here().filter((l) => this.sel.includes(l.id) && l.color && !l.gone).map((l) => l.id);
      if (!ids.length) return;
      this.drag = ids;
      this.sel = ids;
      e.currentTarget.setPointerCapture(e.pointerId);
      if (!pin) move(e);
    };
    const up = () => { this.drag = undefined; };
    const key = (e, ids, [h, s]) => {
      const step = { ArrowLeft: [-5, 0], ArrowRight: [5, 0], ArrowUp: [0, 5], ArrowDown: [0, -5] }[e.key];
      if (!step) return;
      e.preventDefault();
      this.sel = ids;
      this.setColor(ids, h + step[0], s + step[1]);
    };
    return html`<div class="wheel" @pointerdown=${down} @pointermove=${move} @pointerup=${up} @pointercancel=${up}>
      ${groups.map((g) => {
        const q = place(g.lamps[0]);
        const a = (q[0] * Math.PI) / 180;
        const r = (Math.min(100, q[1]) / 100) * 45;
        const ids = g.lamps.map((l) => l.id);
        const names = g.lamps.map((l) => l.name).join(", ");
        return html`<button class="pin ${g.sel ? "sel" : ""}" data-ids=${ids.join(" ")} aria-label=${names} title=${names}
          style=${styleMap({ left: `${50 + r * Math.sin(a)}%`, top: `${50 - r * Math.cos(a)}%`, background: rgb(...q) })}
          @keydown=${(e) => key(e, ids, q)} @click=${() => { this.sel = ids; }}>${ids.length > 1 ? ids.length : ""}</button>`;
      })}
    </div>`;
  }

  chosen() {
    const all = this.here().filter((l) => this.sel.includes(l.id) && !l.gone);
    const l = all[0];
    if (!l) return html`<div class="box lamp muted">${this.T("Gerade ist keine Lampe erreichbar.", "No lamp can be reached right now.")}</div>`;
    const b = Math.round(l.b ?? 1);
    const k = l.k ?? 2700;
    return html`<div class="box lamp">
      <div class="line">
        <div class="grow"><div class="strong" style="font-size: 19px">${all.length > 1 ? this.T(`${all.length} Lampen`, `${all.length} lamps`) : l.name}</div>
          <div class="muted">${all.length > 1 ? all.map((x) => x.name).join(", ") : `${this.brand(l.id)} · ${words(l, this.de)}`}</div></div>
        <button class="switch" role="switch" aria-checked=${String(l.on)} aria-label=${l.name} @click=${() => this.setOn(all, !l.on)}><i></i></button>
      </div>
      ${l.dim ? html`<label class="line"><span>${this.T("Helligkeit", "Brightness")}</span>${this.slider({
        label: this.T("Helligkeit", "Brightness"), value: b, fill: this.track(l.on ? b : 0, l.on && !l.fx ? this.paint(l) : undefined),
        set: (v) => all.forEach((x) => this.setBri(x, v)),
      })}<span class="num">${l.on ? `${b} %` : this.T("Aus", "Off")}</span></label>` : nothing}
      ${l.temp ? html`<label class="line"><span>${this.T("Weißton", "White")}</span>${this.slider({
        label: this.T("Weißton", "White"), value: k, min: l.minK, max: l.maxK, step: 50,
        fill: "linear-gradient(90deg,#ffa04a,#ffd9ad 45%,#fff 75%,#dfeaff)", set: (v) => all.forEach((x) => this.setWhite(x, v)),
      })}<span class="num">${l.on && l.m === "w" && l.k ? `${k} K` : ""}</span></label>` : nothing}
      ${all.length === 1 && l.effects.length ? html`<label class="line"><span>${this.T("Effekt", "Effect")}</span>
        <select class="field" @change=${(e) => {
          const effect = e.target.value;
          this.light(l.id, { on: true, fx: PLAIN.includes(effect.toLowerCase()) ? undefined : effect }, { effect });
        }}>${[...new Set([l.effects.find((e) => PLAIN.includes(e.toLowerCase())), ...l.effects].filter(Boolean))].map((e) =>
          html`<option value=${e} ?selected=${e === l.fx || (!l.fx && PLAIN.includes(e.toLowerCase()))}>${PLAIN.includes(e.toLowerCase()) ? this.T("Kein Effekt", "No effect") : e}</option>`)}</select></label>` : nothing}
    </div>`;
  }

  // --- own scenes ---

  bars(lights) {
    return lights.map((l) => html`<span style=${styleMap({
      height: l.on ? `${Math.max(8, l.m === "s" ? 60 : l.b ?? 40)}%` : "4px",
      background: this.paint(l),
    })}></span>`);
  }

  ownScenes() {
    const scenes = this.scenesOf(this.room);
    const active = this.active;
    const current = scenes.find((s) => `o:${s.id}` === active?.key);
    const managed = new Set(this.view.lamps.map((l) => l.id));
    return html`<section class="stack">
      <div class="between"><h2>${this.T("Meine Szenen", "My scenes")}</h2>
        <button class="pill main" @click=${() => { this.dlg = { kind: "save", name: "", skip: {} }; }}>${this.T("Aktuelles Licht speichern", "Save current light")}</button></div>
      ${scenes.length ? html`<div class="own">${scenes.map((s) => {
        const lights = Object.entries(s.lamps).filter(([id]) => managed.has(id)).map(([, l]) => l);
        return html`<button class="box" aria-pressed=${String(s === current)} @click=${() => this.send("activate", { room: this.room, key: `o:${s.id}` })}>
          <span class="bars" aria-hidden="true">${this.bars(lights)}</span><span class="strong">${s.name}</span>
          <span class="small">${this.T(`${lights.length} ${lights.length === 1 ? "Lampe" : "Lampen"}`, `${lights.length} ${lights.length === 1 ? "lamp" : "lamps"}`)}</span></button>`;
      })}</div>` : html`<div class="muted">${this.T("Noch keine Szene für diesen Raum. Stell die Lampen ein und speichere das Licht.", "No scene for this room yet. Set the lamps and save the light.")}</div>`}
      ${current ? html`<div class="line" style="flex-wrap: wrap"><span class="grow muted" style="flex-basis: 160px">${current.name} ${active.dirty ? this.T("wurde verändert", "was changed") : this.T("ist aktiv", "is active")}</span>
        ${active.dirty && !active.wandering ? html`<button class="pill" @click=${() => this.change("scene/overwrite", { scene: current.id }, this.T(`${current.name} gespeichert`, `${current.name} saved`))}>${this.T("Änderung übernehmen", "Keep change")}</button>` : nothing}
        <button class="pill" @click=${() => { this.dlg = { kind: "rename", scene: current.id, name: current.name }; }}>${this.T("Umbenennen", "Rename")}</button>
        <button class="pill" @click=${() => this.change("scene/delete", { scene: current.id }, this.T(`${current.name} gelöscht`, `${current.name} deleted`))}>${this.T("Löschen", "Delete")}</button></div>` : nothing}
    </section>`;
  }

  // --- wandering colors ---

  // Sliders answer at once, Home Assistant hears about it shortly after.
  setPace(change) {
    this.pace = { room: this.room, ...(this.pace.room === this.room ? this.pace : {}), ...change };
    this.tick = Math.random();
    clearTimeout(this.paceTimer);
    this.paceTimer = setTimeout(async () => {
      const { room, ...data } = this.pace;
      await this.send("settings", { room, ...data });
      this.pace = {};
      this.tick = Math.random();
    }, "dynamic" in change ? 0 : 350);
  }

  wander() {
    const set = { ...this.view.settings[this.room], ...(this.pace.room === this.room ? this.pace : {}) };
    const active = this.active;
    const stops = fadeStops(set.interval);
    const fade = Math.min(set.fade, set.interval);
    const [i, f] = [closest(INTERVALS, set.interval), closest(stops, fade)];
    const every = this.T(`alle ${duration(set.interval, true)}`, `every ${duration(set.interval, false)}`);
    const turn = !fade ? this.T("sofort", "at once")
      : duration(fade, this.de) + (fade >= set.interval ? this.T(", fließt ohne Pause", ", flows without a pause") : "");
    const slow = active?.wandering && active.interval > set.interval + 0.05;
    const still = set.dynamic && active && !active.wandering && !this.pace.room && this.here().some((l) => l.on);
    return html`<div class="stack" style="gap: 6px">
      <label class="line" style="min-height: 44px; font-size: 15px; cursor: pointer"><input type="checkbox" .checked=${live(!!set.dynamic)}
        @change=${(e) => this.setPace({ dynamic: e.target.checked })}>${this.T("Farben wandern lassen", "Let colors wander")}</label>
      ${set.dynamic ? html`<div class="box pace">
        <label><span class="between" style="flex-wrap: nowrap"><span class="strong">${this.T("Neue Farben", "New colors")}</span><span class="muted">${every}</span></span>
          <span class="line small">${this.T("Langsam", "Slow")}${this.slider({ label: this.T("Neue Farben", "New colors"), text: every, value: i, min: 0, max: INTERVALS.length - 1,
            fill: this.track((i / (INTERVALS.length - 1)) * 100), set: (v) => this.setPace({ interval: INTERVALS[v] }) })}${this.T("Schnell", "Fast")}</span></label>
        <label><span class="between" style="flex-wrap: nowrap"><span class="strong">${this.T("Überblenden", "Fade")}</span><span class="muted">${turn}</span></span>
          <span class="line small">${this.T("Hart", "Hard")}${this.slider({ label: this.T("Überblenden", "Fade"), text: turn, value: f, min: 0, max: stops.length - 1,
            fill: this.track((f / (stops.length - 1)) * 100), set: (v) => this.setPace({ fade: stops[v] }) })}${this.T("Weich", "Soft")}</span></label>
        ${slow ? html`<div class="small" style="padding-bottom: 8px">${this.T(`Bei so vielen Lampen wechseln die Farben alle ${duration(active.interval, true)}, damit das Funknetz mitkommt.`, `With this many lamps colors change every ${duration(active.interval, false)} so that the radio network keeps up.`)}</div>` : nothing}
        ${still ? html`<div class="small" style="padding-bottom: 8px">${this.T("Diese Szene hat nur eine Farbe, hier wandert nichts.", "This scene has one color only, nothing wanders here.")}</div>` : nothing}
      </div>` : nothing}
    </div>`;
  }

  // --- gallery ---

  presetName(p) {
    return this.de ? p.de : p.en;
  }

  galleryGroups() {
    const q = this.q.trim().toLowerCase();
    return this.gallery.groups
      .filter((g) => q || !this.cat || g.id === this.cat)
      .map((g) => ({ ...g, items: g.presets.map((id) => this.gallery.byId[id])
        .filter((p) => !q || `${p.de} ${p.en} ${g.de} ${g.en}`.toLowerCase().includes(q)) }))
      .filter((g) => g.items.length);
  }

  find() {
    const count = this.gallery.presets.length;
    return html`<div class="find">
      <input class="field" type="search" aria-label=${this.T("Galerie durchsuchen", "Search the gallery")} placeholder=${this.T(`${count} Szenen durchsuchen`, `Search ${count} scenes`)}
        .value=${live(this.q)} @input=${(e) => { this.q = e.target.value; }}>
      <select class="field" aria-label=${this.T("Gruppe", "Group")} @change=${(e) => { this.cat = e.target.value; this.q = ""; }}>
        ${this.allGroups === false ? nothing : html`<option value="" ?selected=${!this.cat}>${this.T("Alle Gruppen", "All groups")}</option>`}
        ${this.gallery.groups.map((g) => html`<option value=${g.id} ?selected=${this.cat === g.id}>${this.de ? g.de : g.en}</option>`)}
      </select></div>`;
  }

  nowPlaying() {
    const active = this.active;
    const p = active?.key.startsWith("p:") && this.gallery.byId[active.key.slice(2)];
    if (!p || active.dirty) return nothing;
    const from = p.source === "hue" ? `Hue: ${p.en}` : this.T("Eigene Kreation", "Made for Lichtstudio");
    return html`<div class="box now"><span class="grow" style="flex-basis: 130px"><span class="strong" style="display: block">${this.presetName(p)}</span>
      <span class="small">${from}${p.day ? this.T(", Verlauf nachempfunden", ", course recreated") : ""}</span></span>
      <span class="dots" aria-hidden="true">${colorsOf(p).map((q) => html`<span style=${styleMap({ background: rgb(...q) })}></span>`)}</span>
      ${p.colors ? html`<button class="link" @click=${() => this.send("shuffle", { room: this.room })}>${this.T("Farben neu mischen", "Shuffle colors")}</button>` : nothing}</div>`;
  }

  tiles() {
    const key = this.active?.key;
    return guard([this.gallery, this.q, this.cat, key, this.room, this.de], () => {
      const groups = this.galleryGroups();
      if (!groups.length) return html`<div class="muted">${this.T("Keine Szene mit diesem Namen gefunden.", "No scene with this name found.")}</div>`;
      return groups.map((g) => html`<div role="group" aria-label=${this.de ? g.de : g.en}>
        <h3>${this.de ? g.de : g.en}<span>${g.id === "24_hours" ? this.T(" (Verlauf nachempfunden)", " (course recreated)") : g.id === "lichtstudio" ? this.T(" (eigene Szenen)", " (scenes of its own)") : ""}</span></h3>
        <div class="tiles">${g.items.map((p) => this.tile(p, key === `p:${p.id}`))}</div></div>`);
    });
  }

  tile(p, on) {
    const a = art(p);
    return html`<button class="tile" aria-pressed=${String(on)} title=${p.en} style=${styleMap({ background: a.bg })}
      @click=${() => this.send("activate", { room: this.room, key: `p:${p.id}` })}>
      <svg aria-hidden="true" viewBox="0 0 160 100" preserveAspectRatio="xMidYMid slice"><path d=${a.stars} stroke="#fff" stroke-width="1.3" stroke-linecap="round" opacity=".85"></path><circle cx=${a.cx} cy=${a.cy} r=${a.r} fill=${a.c0}></circle><path d=${a.p1} fill=${a.c1}></path><path d=${a.p2} fill=${a.c2}></path><path d=${a.p3} fill=${a.c3}></path></svg>
      <b>${this.de ? breakable(p.de) : p.en}</b>${p.day ? html`<em>${this.T("24 Std.", "24 h")}</em>` : nothing}</button>`;
  }

  toastBox() {
    if (!this.toast) return nothing;
    const { text, undo } = this.toast;
    return html`<div class="toast" role="status"><div><span>${text}</span>
      ${undo ? html`<button class="link" @click=${async () => { this.toast = undefined; await this.send("undo", { undo }); }}>${this.T("Rückgängig", "Undo")}</button>` : nothing}
      <button style="width: 44px" aria-label=${this.T("Meldung schließen", "Close message")} @click=${() => { this.toast = undefined; }}>${icon("M6 6 18 18M18 6 6 18", 20)}</button></div></div>`;
  }

  // --- dialogs ---

  // Lights and, after typing, switches that are not in Lichtstudio yet.
  others(domain) {
    const taken = new Set(this.view.lamps.map((l) => l.id));
    return Object.keys(this.hass.states)
      .filter((id) => id.startsWith(`${domain}.`) && !taken.has(id))
      .filter((id) => {
        const a = this.hass.states[id].attributes;
        const entry = this.hass.entities?.[id];
        return !a.entity_id && !a.is_hue_group && !entry?.hidden && !entry?.entity_category;
      })
      .map((id) => this.read(id, { room: this.areaOf(id) }));
  }

  areaOf(id) {
    const entry = this.hass.entities?.[id];
    return entry?.area_id ?? this.hass.devices?.[entry?.device_id]?.area_id ?? NONE;
  }

  kindOf(l) {
    if (l.color) return this.T("Farbe", "Color");
    if (l.temp) return this.T("nur Weißtöne", "whites only");
    return l.dim ? this.T("nur dimmbar", "dimmable only") : this.T("nur an und aus", "on and off only");
  }

  dialog() {
    const d = this.dlg;
    if (!d) return nothing;
    const close = () => { this.dlg = undefined; };
    const { title, text, body, go, goText, stop } = this[`dlg_${d.kind}`](d);
    return html`<dialog aria-label=${title} @cancel=${close} @close=${close} @click=${(e) => { if (e.target.localName === "dialog") close(); }}>
      <header><h2>${title}</h2>${text ? html`<div class="muted">${text}</div>` : nothing}</header>
      <main>${body}</main>
      <footer><button class="pill line-only" @click=${close}>${this.T("Abbrechen", "Cancel")}</button>
        ${go ? html`<button class="pill main" ?disabled=${stop} @click=${go}>${goText}</button>` : nothing}</footer></dialog>`;
  }

  set(change) {
    this.dlg = { ...this.dlg, ...change };
  }

  nameField(label, placeholder = "") {
    return html`<label class="stack strong" style="gap: 6px; font-size: 15px">${label}<input class="field" type="text" maxlength="80" placeholder=${placeholder}
      .value=${live(this.dlg.name)} @input=${(e) => this.set({ name: e.target.value })}></label>`;
  }

  roomChips() {
    const areas = Object.values(this.hass.areas ?? {}).map((a) => a.area_id);
    return html`<div class="strong" style="font-size: 15px">${this.T("Raum", "Room")}</div><div class="chips">${[...areas, NONE].map((id) =>
      html`<button class="pill line-only" aria-pressed=${String(this.dlg.room === id)} @click=${() => this.set({ room: id })}>${this.roomName(id)}</button>`)}</div>`;
  }

  dlg_pick(d) {
    const old = d.replace && this.read(d.replace, this.view.lamps.find((l) => l.id === d.replace));
    const q = (d.q ?? "").trim().toLowerCase();
    const hit = (l) => !q || `${l.name} ${l.id} ${this.roomName(l.room)}`.toLowerCase().includes(q);
    const lights = this.others("light").filter(hit).sort((a, b) => b.color - a.color || a.name.localeCompare(b.name));
    const switches = q ? this.others("switch").filter(hit).slice(0, 25) : [];
    const go = (l) => old
      ? this.change("lamp/replace", { lamp: old.id, new: l.id }, this.T(`${old.name} ersetzt, alle Szenen übernommen`, `${old.name} replaced, all scenes kept`))
      : (this.dlg = { kind: "place", lamp: l, name: l.name, room: l.room });
    const list = (items) => items.map((l) => html`<button class="pick" @click=${() => go(l)}><span class="dot" style=${styleMap({ background: l.color ? RAINBOW : rgb(35, 40) })}></span>
      <span class="grow"><span class="strong">${l.name}</span><span class="small">${this.brand(l.id)} · ${this.kindOf(l)}${l.room === NONE ? "" : ` · ${this.roomName(l.room)}`}${l.gone ? this.T(" · nicht erreichbar", " · unreachable") : ""}</span></span></button>`);
    return {
      title: old ? this.T(`${old.name} ersetzen`, `Replace ${old.name}`) : this.T("Lampe hinzufügen", "Add lamp"),
      text: old ? this.T("Die neue Lampe bekommt Name, Raum und alle Szenenfarben der alten.", "The new lamp gets name, room and all scene colors of the old one.")
        : this.T("Diese Lampen kennt Home Assistant schon, sie sind aber noch nicht im Lichtstudio.", "Home Assistant knows these lamps, but they are not in Lichtstudio yet."),
      body: html`<input class="field" type="search" style="flex: none" aria-label=${this.T("Lampe oder Schalter suchen", "Search lamp or switch")} placeholder=${this.T("Lampe oder Schalter suchen", "Search lamp or switch")} .value=${live(d.q ?? "")} @input=${(e) => this.set({ q: e.target.value })}>
        ${list(lights)}${switches.length ? html`<div class="strong">${this.T("Schalter", "Switches")}</div>${list(switches)}` : nothing}
        ${lights.length || switches.length ? nothing : html`<div class="muted">${q ? this.T("Nichts gefunden.", "Nothing found.") : this.T("Alle Lampen sind schon im Lichtstudio. Für einen Schalter tippe seinen Namen ein.", "All lamps are in Lichtstudio already. For a switch type its name.")}</div>`}`,
    };
  }

  // Scenes that have to be asked about when a lamp comes into a room.
  open(d) {
    return this.view.scenes.filter((s) => (s.room === d.room || s.room === HOME) && !(d.lamp.id in s.lamps));
  }

  dlg_place(d) {
    const scenes = this.open(d);
    return {
      title: this.T("Wo hängt die Lampe?", "Where is the lamp?"),
      text: `${this.brand(d.lamp.id)}, ${this.kindOf(d.lamp)}`,
      body: html`${this.nameField("Name")}${this.roomChips()}`,
      stop: !d.name.trim(),
      goText: scenes.length ? this.T("Weiter zu den Szenen", "On to the scenes") : this.T("Hinzufügen", "Add"),
      go: () => (scenes.length ? this.set({ kind: "ask", choices: {} }) : this.addLamp({})),
    };
  }

  async addLamp(lights) {
    const { lamp, name, room } = this.dlg;
    const data = { lamp: lamp.id, lights };
    if (name.trim() !== lamp.name) data.name = name.trim();
    if (room !== this.areaOf(lamp.id)) data.room = room;
    const count = Object.values(lights).filter(Boolean).length;
    await this.change("lamp/add", data, this.T(`${name.trim()} hinzugefügt`, `${name.trim()} added`) +
      (count ? this.T(`, in ${count} ${count === 1 ? "Szene" : "Szenen"} eingebaut`, `, part of ${count} ${count === 1 ? "scene" : "scenes"} now`) : ""));
    this.goRoom(room);
    this.sel = [lamp.id];
  }

  dlg_ask(d) {
    const scenes = this.open(d);
    const { lamp } = d;
    const name = d.name.trim();
    const choiceOf = (s, options) => d.choices[s.id] ?? (options.length ? { kind: "color", i: 0 } : { kind: "off" });
    const lightsOf = (s) => Object.values(s.lamps);
    const card = (s) => {
      const options = suggest(lightsOf(s), lamp);
      const choice = choiceOf(s, options);
      const light = answer(lightsOf(s), lamp, choice);
      const pick = (c) => this.set({ choices: { ...d.choices, [s.id]: c } });
      const opt = (on, label, text, background, c) => html`<button class="opt ${text ? "txt" : ""}" aria-pressed=${String(on)} aria-label=${label} title=${label}
        style=${styleMap(background ? { background } : {})} @click=${() => pick(c)}>${text}</button>`;
      return html`<div class="ask"><div class="line" style="align-items: flex-end"><div class="grow"><div class="strong" style="font-size: 17px">${s.name}${s.room === HOME ? this.T(" (ganzes Haus)", " (whole home)") : ""}</div>
          <div class="muted">${light ? `${name}: ${words(light, this.de)}` : this.T("Lampe bleibt, wie sie ist", "Lamp stays as it is")}</div></div>
          <div class="bars" aria-hidden="true">${this.bars(lightsOf(s))}${light ? html`<span style=${styleMap({ flex: "0 0 14px", height: light.on ? `${Math.max(8, light.b ?? 60)}%` : "4px", background: this.paint(light), boxShadow: "0 0 0 2px var(--text)" })}></span>` : nothing}</div></div>
        <div class="chips">
          ${options.map((o, i) => opt(choice.kind === "color" && choice.i === i, words(o, this.de) + (i ? "" : this.T(", Vorschlag", ", suggested")), o.m === "s" ? this.T("An", "On") : "", o.m === "s" ? "" : this.paint(o), { kind: "color", i }))}
          ${lamp.color ? opt(choice.kind === "own", this.T("Eigene Farbe wählen", "Choose a color"), this.T("Eigene", "Own"), "", { kind: "own", h: choice.h ?? 200 }) : nothing}
          ${opt(choice.kind === "off", this.T("In dieser Szene aus", "Off in this scene"), this.T("Aus", "Off"), "", { kind: "off" })}
          ${opt(choice.kind === "skip", this.T("Szene fasst die Lampe nicht an", "The scene leaves the lamp alone"), this.T("Auslassen", "Leave out"), "", { kind: "skip" })}</div>
        ${choice.kind === "own" ? html`<label class="line">${this.T("Farbton", "Hue")}${this.slider({ label: this.T("Farbton", "Hue"), value: choice.h, min: 0, max: 359,
          fill: "linear-gradient(90deg,#f33,#ff3,#3f3,#3ff,#33f,#f3f,#f33)", set: (h) => pick({ kind: "own", h }) })}</label>` : nothing}</div>`;
    };
    return {
      title: this.T(`Welche Farbe bekommt ${name}?`, `Which color does ${name} get?`),
      text: this.T("Vorgeschlagen ist jeweils die Farbe, die in der Szene am seltensten vorkommt. Galerie-Szenen verteilen sich von selbst neu.", "The suggestion is the color that is rarest in the scene. Gallery scenes spread out on their own."),
      body: scenes.map(card),
      goText: this.T(`In ${scenes.length} ${scenes.length === 1 ? "Szene" : "Szenen"} übernehmen`, `Use in ${scenes.length} ${scenes.length === 1 ? "scene" : "scenes"}`),
      go: () => this.addLamp(Object.fromEntries(scenes.map((s) => [s.id, answer(lightsOf(s), lamp, choiceOf(s, suggest(lightsOf(s), lamp)))]))),
    };
  }

  dlg_lamp(d) {
    const l = this.read(d.id, this.view.lamps.find((x) => x.id === d.id));
    const used = this.view.scenes.filter((s) => d.id in s.lamps);
    const remove = (wipe) => this.change("lamp/remove", { lamp: d.id, wipe }, this.T(`${l.name} entfernt`, `${l.name} removed`));
    const row = (title, info, go) => html`<button class="pick" @click=${go}><span class="grow"><span class="strong">${title}</span><span class="small">${info}</span></span></button>`;
    return {
      title: l.name,
      text: used.length ? this.T(`Kommt vor in: ${used.map((s) => s.name).join(", ")}.`, `Part of: ${used.map((s) => s.name).join(", ")}.`) : this.T("Die Lampe kommt in keiner eigenen Szene vor.", "The lamp is not part of an own scene."),
      body: html`${this.nameField("Name")}${this.roomChips()}
        ${l.color ? html`<label class="line" style="min-height: 50px; cursor: ${l.fades ? "pointer" : "default"}"><input type="checkbox" .checked=${live(!l.fades || !!d.soft)} ?disabled=${!l.fades} @change=${(e) => this.set({ soft: e.target.checked })}>
          <span><span class="strong" style="display: block">${this.T("In kleinen Schritten überblenden", "Fade in small steps")}</span><span class="small">${l.fades ? this.T("Einschalten, wenn die Lampe beim Wandern springt, statt weich überzublenden", "Turn on if this lamp jumps instead of fading while colors wander") : this.T("Diese Lampe kann nicht selbst überblenden, das übernimmt Lichtstudio", "This lamp cannot fade on its own, Lichtstudio does it")}</span></span></label>` : nothing}
        ${row(this.T("Durch andere Lampe ersetzen", "Replace with another lamp"), this.T("Die neue übernimmt Name, Raum und alle Szenenfarben", "The new one takes over name, room and all scene colors"), () => { this.dlg = { kind: "pick", replace: d.id }; })}
        ${row(this.T("Entfernen, Szenenfarben merken", "Remove, keep scene colors"), this.T("Kommt sie zurück, leuchtet sie wieder wie vorher", "If it comes back, it lights up as before"), () => remove(false))}
        ${row(this.T("Entfernen und aus allen Szenen löschen", "Remove and delete from all scenes"), this.T("Bei einer Rückkehr werden die Farben neu abgefragt", "If it comes back, its colors are asked for again"), () => remove(true))}`,
      stop: !d.name.trim(),
      goText: this.T("Speichern", "Save"),
      go: () => {
        const original = this.hass.states[d.id]?.attributes.friendly_name;
        this.change("lamp/update", { lamp: d.id, soft: !!d.soft, name: d.name.trim() === original ? null : d.name.trim(), room: d.room === this.areaOf(d.id) ? null : d.room },
          this.T(`${d.name.trim()} gespeichert`, `${d.name.trim()} saved`));
      },
    };
  }

  dlg_save(d) {
    const lamps = this.here().filter((l) => !l.gone);
    const chosen = lamps.filter((l) => !d.skip[l.id]);
    const known = this.scenesOf(this.room).some((s) => s.name.toLowerCase() === d.name.trim().toLowerCase());
    return {
      title: this.T("Aktuelles Licht speichern", "Save current light"),
      text: this.T("Abgewählte Lampen fasst die Szene später nicht an.", "The scene leaves alone the lamps you uncheck."),
      body: html`${this.nameField(this.T("Name der Szene", "Name of the scene"), this.T("z. B. Spieleabend", "e.g. Game night"))}
        ${known ? html`<div class="small">${this.T("Diese Szene gibt es schon, sie wird ersetzt.", "This scene exists already, it will be replaced.")}</div>` : nothing}
        <div class="checks">${lamps.map((l) => html`<label><input type="checkbox" .checked=${live(!d.skip[l.id])} @change=${(e) => this.set({ skip: { ...d.skip, [l.id]: !e.target.checked } })}>
          <span class="dot" style=${styleMap({ background: this.paint(l) })}></span><span class="grow"><span class="strong" style="display: block; font-size: 15px">${l.name}</span><span class="small">${words(l, this.de)}</span></span></label>`)}</div>`,
      stop: !d.name.trim() || !chosen.length,
      goText: this.T(`${chosen.length} ${chosen.length === 1 ? "Lampe" : "Lampen"} speichern`, `Save ${chosen.length} ${chosen.length === 1 ? "lamp" : "lamps"}`),
      go: () => this.change("scene/save", { room: this.room, name: d.name.trim(), lamps: chosen.map((l) => l.id) }, this.T(`${d.name.trim()} gespeichert`, `${d.name.trim()} saved`)),
    };
  }

  dlg_rename(d) {
    return {
      title: this.T("Szene umbenennen", "Rename scene"),
      body: this.nameField(this.T("Name der Szene", "Name of the scene")),
      stop: !d.name.trim(),
      goText: this.T("Speichern", "Save"),
      go: () => this.change("scene/rename", { scene: d.scene, name: d.name.trim() }, this.T(`${d.name.trim()} gespeichert`, `${d.name.trim()} saved`)),
    };
  }

  waiting() {
    return html`<div class="muted" style="padding: 24px">${this.problem
      ? this.T("Lichtstudio antwortet nicht. Ich versuche es weiter.", "Lichtstudio does not respond. Trying again.") : this.T("Lädt …", "Loading …")}</div>`;
  }
}
