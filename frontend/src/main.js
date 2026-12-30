import { html, nothing } from "lit";
import { styleMap } from "lit/directives/style-map.js";
import { HOME, LichtstudioBase, icon } from "./base.js";
import { place, rgb, words } from "./color.js";

const LAST_ROOM = "lichtstudio-room";
const TABS = [
  ["light", "Licht", "Light", "M12 3v2M4.6 6.6 6 8M19.4 6.6 18 8M3 14h2M19 14h2M8 14a4 4 0 1 1 8 0c0 2-1.6 2.6-1.6 4.5H9.6C9.6 16.6 8 16 8 14ZM10 21.5h4"],
  ["scenes", "Szenen", "Scenes", "M4 4h7v7H4ZM13 4h7v7h-7ZM4 13h7v7H4ZM13 13h7v7h-7Z"],
  ["lamps", "Lampen", "Lamps", "M4 6h2M10 6h10M4 12h2M10 12h10M4 18h2M10 18h10"],
];

class LichtstudioPanel extends LichtstudioBase {
  static properties = {
    ...LichtstudioBase.properties,
    narrow: { type: Boolean },
    small: { state: true },
    tab: { state: true },
  };

  constructor() {
    super();
    this.tab = "light";
  }

  connectedCallback() {
    super.connectedCallback();
    this.sizes = new ResizeObserver(() => {
      const box = this.getBoundingClientRect();
      this.small = box.width < 900;
      this.style.setProperty("--ls-left", `${box.left}px`);
      this.style.setProperty("--ls-width", `${box.width}px`);
    });
    this.sizes.observe(this);
  }

  disconnectedCallback() {
    super.disconnectedCallback();
    this.sizes.disconnect();
  }

  firstRoom() {
    let last;
    try { last = localStorage.getItem(LAST_ROOM); } catch { /* private mode */ }
    return this.roomIds().includes(last) ? last : super.firstRoom();
  }

  goRoom(id) {
    super.goRoom(id);
    try { localStorage.setItem(LAST_ROOM, id); } catch { /* private mode */ }
  }

  render() {
    const menu = this.narrow || this.hass?.dockedSidebar === "always_hidden";
    return html`<div class="back"></div>
      <div class="bar">${menu ? html`<button aria-label=${this.T("Menü", "Menu")} @click=${() => this.dispatchEvent(new Event("hass-toggle-menu", { bubbles: true, composed: true }))}>${icon("M4 6h16M4 12h16M4 18h16")}</button>` : nothing}
        <span style="padding: 0 8px">Lichtstudio</span></div>
      ${this.view && this.gallery && this.hass ? this.page() : this.waiting()}
      ${this.toastBox()}${this.view ? this.dialog() : nothing}`;
  }

  page() {
    if (!this.view.lamps.length) {
      return html`<div class="page"><div class="box stack" style="padding: 24px; align-items: flex-start"><h2>${this.T("Noch keine Lampen", "No lamps yet")}</h2>
        <div class="muted">${this.T("Hol zuerst die Lampen ins Lichtstudio, die Home Assistant schon kennt.", "First add the lamps that Home Assistant knows.")}</div>${this.addButton()}</div></div>`;
    }
    const show = (tab) => !this.small || this.tab === tab;
    return html`<div class="page ${this.small ? "mobile" : ""}">
      <nav class="rooms" aria-label=${this.T("Räume", "Rooms")}>${this.roomIds().map((id) => this.roomChip(id))}</nav>
      ${this.roomHead()}
      <div class="cols">
        ${show("light") || show("lamps") ? html`<div class="left">
          ${show("light") ? html`<section class="stack">${this.wheel()}${this.chosen()}</section>` : nothing}
          ${show("lamps") ? this.lampList() : nothing}</div>` : nothing}
        ${show("scenes") ? html`<div class="right">${this.ownScenes()}
          <section class="stack"><div class="stack" style="gap: 4px"><h2>${this.T("Szenengalerie", "Scene gallery")}</h2>${this.wander()}</div>${this.find()}${this.nowPlaying()}${this.tiles()}</section></div>` : nothing}
      </div>
      ${this.small ? html`<nav class="tabs" aria-label=${this.T("Bereiche", "Sections")}>${TABS.map(([id, de, en, d]) =>
        html`<button aria-pressed=${String(this.tab === id)} @click=${() => { this.tab = id; this.scrollIntoView(); }}>${icon(d, 22)}${this.T(de, en)}</button>`)}</nav>` : nothing}
    </div>`;
  }

  roomChip(id) {
    const on = this.lampsIn(id).filter((l) => l.on && !l.gone);
    const color = (l) => rgb(...place(l));
    const background = !on.length ? "var(--disabled-text-color, #888)" : `linear-gradient(135deg,${color(on[0])},${color(on[on.length - 1])})`;
    return html`<button class="pill room" aria-pressed=${String(id === this.room)} @click=${() => this.goRoom(id)}><span aria-hidden="true" style=${styleMap({ background })}></span>${this.roomName(id)}</button>`;
  }

  addButton() {
    if (!this.hass.user?.is_admin) return nothing;
    const found = this.others("light").filter((l) => l.color).length;
    return html`<button class="pill main" @click=${() => { this.dlg = { kind: "pick" }; }}>${this.T("Lampe hinzufügen", "Add lamp")}${found ? this.T(` (${found} neue)`, ` (${found} new)`) : ""}</button>`;
  }

  lampList() {
    const admin = this.hass.user?.is_admin;
    return html`<section class="stack"><div class="between"><h2>${this.T("Lampen", "Lamps")}</h2>
        ${admin ? html`<button class="pill" aria-pressed=${String(this.editing)} @click=${() => { this.editing = !this.editing; }}>${this.editing ? this.T("Fertig", "Done") : this.T("Bearbeiten", "Edit")}</button>` : nothing}</div>
      ${this.addButton()}
      <div class="box lamps">${this.here().map((l) => html`<div class="item ${this.sel.includes(l.id) && !l.gone ? "sel" : ""}">
        <button ?disabled=${l.gone} @click=${() => { this.sel = [l.id]; if (this.small) this.tab = "light"; }}><span class="dot" aria-hidden="true" style=${styleMap({ background: this.paint(l) })}></span>
          <span class="grow"><span class="strong">${l.name}</span><span class="small">${this.brand(l.id)} · ${l.gone ? this.T("nicht erreichbar", "unreachable") : words(l, this.de)}</span></span></button>
        ${this.editing && admin ? html`<button class="link" @click=${() => { this.dlg = { kind: "lamp", id: l.id, name: l.name, room: l.room, soft: l.soft }; }} aria-label=${this.T(`${l.name} ändern`, `Change ${l.name}`)}>${this.T("Ändern", "Change")}</button>`
          : html`<button class="switch" role="switch" aria-checked=${String(l.on && !l.gone)} ?disabled=${l.gone} aria-label=${l.name} @click=${() => this.setOn([l], !l.on)}><i></i></button>`}</div>`)}</div></section>`;
  }
}

class LichtstudioCard extends LichtstudioBase {
  static properties = { ...LichtstudioBase.properties, config: { state: true } };

  allGroups = false;

  static getConfigForm() {
    const de = (document.documentElement.lang || "en").startsWith("de");
    const names = {
      area: de ? "Raum (leer: ganzes Haus)" : "Room (empty: whole home)",
      own: de ? "Eigene Szenen zeigen" : "Show own scenes",
      wander: de ? "Wandernde Farben zeigen" : "Show wandering colors",
      gallery: de ? "Galerie zeigen" : "Show gallery",
    };
    const flag = (name) => ({ name, default: true, selector: { boolean: {} } });
    return {
      schema: [{ name: "area", selector: { area: {} } }, flag("own"), flag("wander"), flag("gallery")],
      computeLabel: (field) => names[field.name],
    };
  }

  static getStubConfig(hass) {
    const area = Object.keys(hass.areas ?? {})[0];
    return area ? { area } : {};
  }

  setConfig(config) {
    this.config = { own: true, wander: true, gallery: true, ...config };
    this.cat = config.group ?? "defaults";
    this.room = undefined;
  }

  getCardSize() {
    return this.config?.gallery ? 10 : 6;
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6 };
  }

  roomIds() {
    return [this.config.area ?? HOME];
  }

  render() {
    if (!this.config) return nothing;
    const { own, wander, gallery } = this.config;
    if (!this.view || !this.gallery) return html`<ha-card>${this.waiting()}</ha-card>`;
    if (!this.here().length) {
      return html`<ha-card><h2>${this.roomName(this.room)}</h2><div class="muted">${this.T("Hier gibt es noch keine Lampen im Lichtstudio.", "No lamps in Lichtstudio here yet.")}</div></ha-card>`;
    }
    return html`<ha-card><div class="stack" style="gap: 20px">${this.roomHead("h2")}${own ? this.ownScenes() : nothing}${wander ? this.wander() : nothing}
      ${gallery ? html`<section class="stack">${this.find()}${this.nowPlaying()}${this.tiles()}</section>` : nothing}</div></ha-card>${this.toastBox()}${this.dialog()}`;
  }
}

// Panel and dashboard load the same file, the elements exist only once.
if (!customElements.get("lichtstudio-panel")) {
  customElements.define("lichtstudio-panel", LichtstudioPanel);
  customElements.define("lichtstudio-card", LichtstudioCard);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "lichtstudio-card",
    name: "Lichtstudio",
    description: "Szenen, wandernde Farben und Helligkeit eines Raums",
    preview: true,
    documentationURL: "https://github.com/DavidPasch/ha-lichtstudio",
  });
}
