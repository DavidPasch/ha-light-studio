import { css } from "lit";

// Only variables of the active Home Assistant theme, no colors of its own for the interface.
export const styles = css`
  :host {
    --card: var(--ha-card-background, var(--card-background-color, #fff));
    --radius: var(--ha-card-border-radius, 12px);
    --text: var(--primary-text-color);
    --soft: var(--secondary-text-color);
    --accent: var(--primary-color);
    --solid: var(--primary-background-color);
    --track: var(--divider-color, rgba(127, 127, 127, 0.4));
    --hair: color-mix(in srgb, var(--primary-text-color) 13%, transparent);
    --raised: color-mix(in srgb, var(--primary-text-color) 6%, transparent);
    /* Height of everything that can be touched, larger for fingers. */
    --hit: 32px;
    --thumb: 14px;
    display: block;
    color: var(--text);
    font-family: var(--ha-font-family-body, var(--paper-font-body1_-_font-family, Roboto, sans-serif));
    font-size: 14px;
    line-height: 1.4;
    -webkit-tap-highlight-color: transparent;
  }
  @media (pointer: coarse) { :host { --hit: 44px; --thumb: 20px; } }
  * { box-sizing: border-box; }
  h1, h2, h3 { margin: 0; line-height: 1.25; font-weight: 500; }
  h1 { font-size: 22px; font-weight: 400; }
  h2 { font-size: 15px; }
  button, input, select { font: inherit; color: inherit; }
  button { cursor: pointer; border: 0; background: transparent; }
  button:disabled { cursor: default; opacity: 0.45; }
  button:focus-visible, input:focus-visible, select:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
  .muted { color: var(--soft); font-size: 13px; }
  .small { color: var(--soft); font-size: 12px; }
  .strong { font-weight: 500; }
  .line { display: flex; align-items: center; gap: 10px; }
  .between { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 10px; }
  .grow { flex: 1; min-width: 0; }
  .stack { display: flex; flex-direction: column; gap: 12px; }
  .pill { flex: none; min-height: var(--hit); padding: 0 14px; border: 1px solid var(--hair); border-radius: 22px; font-size: 13px; font-weight: 500; }
  .main { border-color: transparent; background: var(--accent); color: var(--on-accent); }
  .part > header .link + .link { margin-left: -6px; }
  .link { flex: none; min-height: var(--hit); padding: 0 8px; color: var(--accent); font-size: 13px; font-weight: 500; }
  .tool { flex: none; display: grid; place-items: center; width: var(--hit); height: var(--hit); padding: 0; border-radius: 50%; color: var(--soft); }
  .num { flex: none; width: 46px; text-align: right; font-size: 13px; color: var(--soft); font-variant-numeric: tabular-nums; }
  .field { width: 100%; height: max(36px, var(--hit)); border-radius: 10px; border: 1px solid var(--hair); background: transparent; padding: 0 12px; font-size: 14px; }
  select.field option { background: var(--solid); color: var(--text); }
  .field::placeholder { color: var(--soft); opacity: 1; }
  @media (pointer: coarse) { .field { font-size: 16px; } }

  /* One area of the page: thin frame, small title, a hairline below it. */
  .part { background: var(--card); border: 1px solid var(--hair); border-radius: var(--radius); overflow: hidden; }
  .part > header { display: flex; flex-wrap: wrap; align-items: center; gap: 2px 8px; min-height: 46px; padding: 6px 10px 6px 16px; border-bottom: 1px solid var(--hair); }
  .part > header h2 { flex: 1 0 auto; max-width: 100%; }
  .part > .body { padding: 14px 16px 16px; }
  .part > .body.stack > * { min-width: 0; }

  input[type="range"] { appearance: none; -webkit-appearance: none; flex: 1; width: 100%; min-width: 0; height: var(--hit); margin: 0; background: transparent; cursor: pointer; }
  input[type="range"]::-webkit-slider-runnable-track { height: 4px; border-radius: 2px; background: var(--t, var(--track)); }
  input[type="range"]::-moz-range-track { height: 4px; border-radius: 2px; background: var(--t, var(--track)); }
  input[type="range"]::-webkit-slider-thumb { -webkit-appearance: none; width: var(--thumb); height: var(--thumb); margin-top: calc(2px - var(--thumb) / 2); border-radius: 50%; background: #fff; box-shadow: 0 0 0 1px rgba(0, 0, 0, 0.12), 0 1px 3px rgba(0, 0, 0, 0.4); }
  input[type="range"]::-moz-range-thumb { width: var(--thumb); height: var(--thumb); border: 0; border-radius: 50%; background: #fff; box-shadow: 0 0 0 1px rgba(0, 0, 0, 0.12), 0 1px 3px rgba(0, 0, 0, 0.4); }
  input[type="range"]:disabled { opacity: 0.35; cursor: default; }
  input[type="checkbox"] { width: 18px; height: 18px; margin: 0; flex: none; accent-color: var(--accent); }

  .switch { flex: none; display: grid; place-items: center; width: 44px; height: var(--hit); padding: 0; }
  .switch i { position: relative; display: block; width: 34px; height: 18px; border-radius: 9px; background: var(--disabled-text-color, #888); transition: background 0.15s; }
  .switch i::after { content: ""; position: absolute; left: 2px; top: 2px; width: 14px; height: 14px; border-radius: 50%; background: #fff; transition: transform 0.15s; }
  .switch[aria-checked="true"] i { background: var(--switch-checked-track-color, var(--accent)); }
  .switch[aria-checked="true"] i::after { transform: translateX(16px); }

  .bar { position: sticky; top: 0; z-index: 4; display: flex; align-items: center; gap: 4px; height: var(--header-height, 56px); padding: 0 12px; background: var(--app-header-background-color, var(--primary-color)); color: var(--app-header-text-color, var(--text-primary-color)); font-size: 20px; }
  .bar button { width: 48px; height: 48px; padding: 12px; }
  .page { position: relative; min-height: calc(100vh - var(--header-height, 56px)); display: flex; flex-direction: column; gap: 16px; max-width: 1280px; margin: 0 auto; padding: 8px clamp(16px, 2.4vw, 32px) 48px; }
  .back { position: fixed; inset: 0; background: var(--lovelace-background, var(--primary-background-color)); pointer-events: none; }
  .rooms { display: flex; overflow-x: auto; gap: 4px; border-bottom: 1px solid var(--hair); scrollbar-width: none; }
  .rooms::-webkit-scrollbar { display: none; }
  .room { flex: none; display: flex; align-items: center; gap: 7px; min-height: 44px; padding: 2px 12px 0; border-bottom: 2px solid transparent; color: var(--soft); font-size: 14px; }
  .room:focus-visible { outline-offset: -3px; }
  .room[aria-pressed="true"] { border-color: var(--accent); color: var(--text); font-weight: 500; }
  .room span { width: 8px; height: 8px; border-radius: 50%; }
  .head { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 20px; }
  .head label { flex: 1 1 260px; max-width: 460px; }
  .page:not(.mobile) .head .pill { order: 1; }
  .cols { display: flex; flex-wrap: wrap; gap: 16px; align-items: flex-start; }
  .left { flex: 1 1 300px; max-width: 380px; min-width: 0; display: flex; flex-direction: column; gap: 16px; }
  .right { flex: 999 1 520px; min-width: 0; display: flex; flex-direction: column; gap: 16px; }

  .wheel { position: relative; width: 100%; max-width: 272px; aspect-ratio: 1; margin: 4px auto; border-radius: 50%; touch-action: none; cursor: crosshair; background: radial-gradient(closest-side, #fff 0%, rgba(255, 255, 255, 0.55) 38%, rgba(255, 255, 255, 0) 100%), conic-gradient(#ff2a2a, #ffe52a, #2aff4d, #2affff, #2a4dff, #ff2aff, #ff2a2a); }
  .wheel svg { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; }
  .pin { position: absolute; width: 22px; height: 22px; padding: 0; transform: translate(-50%, -50%); z-index: 1; border-radius: 50%; border: 2px solid #fff; color: #0c0d11; font-weight: 600; font-size: 11px; line-height: 1; touch-action: none; cursor: grab; box-shadow: 0 0 0 1px rgba(0, 0, 0, 0.18), 0 1px 4px rgba(0, 0, 0, 0.4); }
  .pin.sel { width: 28px; height: 28px; z-index: 3; box-shadow: 0 0 0 1.5px #0c0d11, 0 2px 6px rgba(0, 0, 0, 0.4); }
  .pin.sec { z-index: 2; }
  .pin::after { content: ""; position: absolute; inset: -11px; border-radius: 50%; }
  .pin.empty { border-style: dashed; }
  .wheel.white { box-shadow: inset 0 0 0 1px var(--hair); }
  .wheel.white .pin { border-color: #fff; }
  .deck { display: flex; align-items: center; justify-content: center; gap: 6px; margin-top: 10px; }
  .deck .tool { color: var(--text); }
  .deck .gap { width: 1px; height: 18px; margin: 0 4px; background: var(--hair); }
  .faces { display: flex; gap: 6px; }
  .face { display: grid; place-items: center; width: var(--hit); height: var(--hit); padding: 0; border-radius: 50%; }
  .face i { display: block; width: 24px; height: 24px; border-radius: 50%; }
  .face.c i { background: radial-gradient(closest-side, #fff 0%, rgba(255, 255, 255, 0) 90%), conic-gradient(#ff2a2a, #ffe52a, #2aff4d, #2affff, #2a4dff, #ff2aff, #ff2a2a); }
  .face.w i { background: linear-gradient(#f3b45d, #fceec1 50%, #fff 88%, #ccf0fc); box-shadow: inset 0 0 0 1px rgba(127, 127, 127, 0.35); }
  .face[aria-pressed="true"] i { outline: 2px solid var(--accent); outline-offset: 2px; }
  .chosen { display: flex; flex-direction: column; gap: 2px; margin-top: 10px; padding-top: 12px; border-top: 1px solid var(--hair); }
  .chosen label { font-size: 13px; }
  .chosen label > span:first-child { flex: none; width: 66px; color: var(--soft); }
  .strip { display: flex; gap: 2px; flex: 1; min-width: 0; }
  .strip button { flex: 1; min-width: 0; height: var(--hit); padding: 0; background: none; font-size: 11px; color: var(--soft); }
  .strip i { display: block; height: 8px; border-radius: 2px; margin-bottom: 3px; }
  .strip button:first-child i { border-radius: 5px 2px 2px 5px; }
  .strip button:last-child i { border-radius: 2px 5px 5px 2px; }
  .strip button[aria-pressed="true"] { color: var(--text); font-weight: 600; }
  .strip button[aria-pressed="true"] i { box-shadow: 0 0 0 2px var(--text); }

  .part > .lamps { padding: 0; }
  .item { display: flex; align-items: center; padding: 0 8px 0 0; }
  .item + .item { border-top: 1px solid var(--hair); }
  .item.sel { background: var(--raised); box-shadow: inset 2px 0 var(--accent); }
  .item > button:first-child { flex: 1; min-width: 0; display: flex; align-items: center; gap: 12px; min-height: 46px; padding: 5px 8px 5px 16px; text-align: left; }
  .item > button:first-child:focus-visible { outline-offset: -3px; }
  .dot { flex: none; width: 20px; height: 20px; border-radius: 50%; box-shadow: inset 0 0 0 1px rgba(127, 127, 127, 0.25); }
  .item .strong, .pick .strong { display: block; font-size: 14px; font-weight: 400; overflow-wrap: anywhere; }
  .item .small, .pick .small { display: block; }

  .own { display: grid; grid-template-columns: repeat(auto-fill, minmax(116px, 1fr)); gap: 8px; }
  .own button { display: flex; flex-direction: column; align-items: stretch; justify-content: flex-start; text-align: left; border: 1px solid var(--hair); border-radius: 10px; padding: 9px 10px 7px; }
  .own button[aria-pressed="true"] { border-color: var(--accent); box-shadow: inset 0 0 0 1px var(--accent); }
  .bars { display: flex; align-items: flex-end; gap: 2px; height: 22px; }
  .bars span { flex: 1; min-width: 0; border-radius: 2px; }
  .own .strong { display: block; margin-top: 6px; font-size: 13px; overflow-wrap: anywhere; }
  .edit { display: flex; flex-wrap: wrap; align-items: center; gap: 0 4px; margin-top: 6px; }

  .pace { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 4px 28px; }
  .pace > .small { grid-column: 1 / -1; }
  .find { display: flex; flex-wrap: wrap; gap: 8px; }
  .find input { flex: 3 1 180px; width: auto; min-width: 0; }
  .find select { flex: 1 1 140px; width: auto; min-width: 0; }
  .now { display: flex; flex-wrap: wrap; align-items: center; gap: 2px 12px; padding: 6px 8px 6px 12px; border-radius: 10px; background: var(--raised); }
  .dots { display: flex; padding-left: 5px; }
  .dots span { width: 16px; height: 16px; margin-left: -5px; border-radius: 50%; }
  h3 { display: flex; align-items: center; gap: 10px; margin: 4px 0 8px; font-size: 12px; color: var(--soft); }
  h3::after { content: ""; flex: 1; height: 1px; background: var(--hair); }
  h3 span { font-weight: 400; }
  .tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(100px, 1fr)); gap: 7px; }
  .tile { position: relative; height: 54px; padding: 0; border-radius: 9px; overflow: hidden; text-align: left; }
  .tile[aria-pressed="true"] { box-shadow: 0 0 0 2px var(--card), 0 0 0 3.5px var(--accent); }
  .tile svg { position: absolute; inset: 0; width: 100%; height: 100%; }
  .tile b { position: absolute; inset: auto 0 0 0; padding: 16px 5px 5px 8px; background: linear-gradient(180deg, rgba(0, 0, 0, 0), rgba(0, 0, 0, 0.7)); color: #fff; font-weight: 500; font-size: 12px; line-height: 14px; overflow-wrap: anywhere; text-shadow: 0 1px 2px rgba(0, 0, 0, 0.8); }
  .tile em { position: absolute; left: 6px; top: 5px; padding: 0 5px; border-radius: 6px; background: rgba(0, 0, 0, 0.6); color: #fff; font-size: 10px; font-style: normal; }
  .slot { position: relative; }
  .slot .tile { width: 100%; }
  .slot .star { position: absolute; right: 0; top: 0; width: 30px; height: 30px; padding: 5px 5px 11px 11px; color: #fff; }
  .slot .star svg { display: block; filter: drop-shadow(0 0 2px rgba(0, 0, 0, 0.7)); }
  .star[aria-pressed="true"] svg { fill: currentColor; }
  .star.tool[aria-pressed="true"] { color: var(--accent); }
  .mini { position: relative; display: block; height: 22px; border-radius: 4px; overflow: hidden; }
  .mini svg { position: absolute; inset: 0; width: 100%; height: 100%; }
  @media (hover: hover) {
    .slot .star[aria-pressed="false"]:not(:focus-visible) { opacity: 0; }
    .slot:hover .star[aria-pressed="false"] { opacity: 1; }
    .tile:hover { filter: brightness(1.12); }
    .own button:hover, .pill:hover:not(.main), .tool:hover, .pick:hover, .item > button:first-child:hover:not(:disabled) { background: var(--raised); }
    .room:hover { color: var(--text); }
  }
  .tile:active { transform: scale(0.97); }

  .tabs { position: sticky; bottom: max(10px, env(safe-area-inset-bottom)); z-index: 3; margin: auto auto 0; width: 100%; max-width: 380px; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); padding: 3px; border: 1px solid var(--hair); border-radius: 26px; background: var(--solid); box-shadow: 0 2px 12px rgba(0, 0, 0, 0.22); }
  .tabs button { min-height: 46px; border-radius: 22px; color: var(--soft); font-weight: 500; font-size: 11px; }
  .tabs button[aria-pressed="true"] { color: var(--accent); background: var(--raised); }
  .tabs svg { display: block; margin: 0 auto 1px; }

  .toast { position: fixed; z-index: 8; bottom: 24px; left: var(--ls-left, 0); width: var(--ls-width, 100%); display: flex; justify-content: center; pointer-events: none; }
  .toast > div { pointer-events: auto; max-width: calc(100% - 32px); display: flex; align-items: center; gap: 6px; padding: 4px 6px 4px 16px; border: 1px solid var(--hair); border-radius: 12px; background: var(--solid); font-size: 14px; box-shadow: 0 4px 18px rgba(0, 0, 0, 0.3); }

  dialog { width: 100%; max-width: 560px; max-height: 86%; padding: 0; border: 1px solid var(--hair); border-radius: var(--radius); overflow: hidden; background: var(--solid); color: var(--text); }
  dialog[open] { display: flex; flex-direction: column; }
  dialog::backdrop { background: rgba(0, 0, 0, 0.5); }
  dialog header { padding: 18px 20px 10px; }
  dialog header h2 { font-size: 18px; }
  dialog header .muted { margin-top: 4px; }
  dialog main { flex: 1 1 auto; min-height: 0; overflow-y: auto; padding: 6px 20px 16px; display: flex; flex-direction: column; gap: 10px; }
  dialog footer { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 8px; padding: 12px 20px 14px; border-top: 1px solid var(--hair); }
  .pick { display: flex; align-items: center; gap: 12px; min-height: 50px; padding: 6px 14px; border: 1px solid var(--hair); border-radius: 10px; text-align: left; }
  .chips { display: flex; flex-wrap: wrap; gap: 6px; }
  .chips .pill[aria-pressed="true"] { border-color: transparent; background: var(--accent); color: var(--on-accent); }
  .ask { padding: 12px 14px; border: 1px solid var(--hair); border-radius: 10px; display: flex; flex-direction: column; gap: 10px; }
  .ask .bars { flex: none; width: 45%; max-width: 200px; height: 32px; }
  .opt { min-width: max(34px, var(--hit)); height: max(34px, var(--hit)); padding: 0; border-radius: 22px; font-weight: 500; font-size: 13px; border: 3px solid var(--solid); box-shadow: 0 0 0 1px var(--track); }
  .opt.txt { padding: 0 12px; }
  .opt[aria-pressed="true"] { box-shadow: 0 0 0 2px var(--text); }
  .checks { display: grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); gap: 0 18px; }
  .checks label { display: flex; align-items: center; gap: 10px; min-height: 44px; cursor: pointer; }

  .mobile.page { padding: 0 12px 12px; gap: 12px; }
  .mobile .rooms { margin: 0 -12px; padding: 0 6px; }
  .mobile .head { padding: 0 4px; }
  .mobile .head label { max-width: none; }
  .mobile .left, .mobile .right { flex: 1 1 100%; max-width: none; gap: 12px; }
  .mobile .own, .mobile .tiles { grid-template-columns: repeat(auto-fill, minmax(98px, 1fr)); }
  .mobile .chosen { max-width: 460px; margin-left: auto; margin-right: auto; }
  .mobile ~ .toast { bottom: 84px; }
  @media (max-width: 600px) {
    dialog { max-width: 100%; max-height: 92%; margin: auto 0 0; border-radius: 16px 16px 0 0; }
    dialog footer { padding-bottom: max(14px, env(safe-area-inset-bottom)); }
  }
  /* On a dashboard the card is the frame, its areas are only set apart by lines. */
  ha-card { padding: 14px 16px 16px; }
  ha-card .part { background: none; border: 0; border-top: 1px solid var(--hair); border-radius: 0; margin-top: 12px; overflow: visible; }
  ha-card .part > header { border: 0; min-height: 0; padding: 8px 0 4px; }
  ha-card .part > .body { padding: 2px 0 0; }
  ha-card .head h2 { font-size: 18px; font-weight: 400; }
  @media (prefers-reduced-motion: reduce) { * { transition: none !important; } }
`;
