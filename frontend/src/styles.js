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
    --raised: color-mix(in srgb, var(--primary-text-color) 9%, transparent);
    display: block;
    color: var(--text);
    font-family: var(--ha-font-family-body, var(--paper-font-body1_-_font-family, Roboto, sans-serif));
    font-size: 16px;
    line-height: 1.4;
    -webkit-tap-highlight-color: transparent;
  }
  * { box-sizing: border-box; }
  h1, h2, h3 { margin: 0; line-height: 1.2; font-weight: 500; }
  h1 { font-size: 32px; }
  h2 { font-size: 22px; }
  button, input, select { font: inherit; color: inherit; }
  button { cursor: pointer; border: 0; background: transparent; }
  button:disabled { cursor: default; opacity: 0.45; }
  button:focus-visible, input:focus-visible, select:focus-visible { outline: 2px solid var(--text); outline-offset: 2px; }
  .muted { color: var(--soft); font-size: 15px; }
  .small { color: var(--soft); font-size: 13px; }
  .strong { font-weight: 500; }
  .box { background: var(--card); border-radius: var(--radius); }
  .line { display: flex; align-items: center; gap: 12px; }
  .between { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px; }
  .grow { flex: 1; min-width: 0; }
  .stack { display: flex; flex-direction: column; gap: 14px; }
  .pill { flex: none; min-height: 44px; padding: 0 18px; border-radius: 22px; background: var(--card); font-weight: 500; }
  .main { background: var(--accent); color: var(--on-accent); }
  .line-only { border: 1px solid var(--track); background: transparent; }
  .link { min-height: 44px; padding: 0 10px; color: var(--accent); font-weight: 500; }
  .num { flex: none; width: 58px; text-align: right; font-variant-numeric: tabular-nums; }
  .field { width: 100%; height: 50px; border-radius: 14px; border: 1px solid var(--track); background: var(--raised); padding: 0 16px; }
  select.field option { background: var(--solid); color: var(--text); }
  .field::placeholder { color: var(--soft); opacity: 1; }

  input[type="range"] { appearance: none; -webkit-appearance: none; flex: 1; width: 100%; min-width: 0; height: 44px; margin: 0; background: transparent; cursor: pointer; }
  input[type="range"]::-webkit-slider-runnable-track { height: 14px; border-radius: 7px; background: var(--t, var(--track)); }
  input[type="range"]::-moz-range-track { height: 14px; border-radius: 7px; background: var(--t, var(--track)); }
  input[type="range"]::-webkit-slider-thumb { -webkit-appearance: none; width: 26px; height: 26px; margin-top: -6px; border-radius: 50%; background: #fff; box-shadow: 0 1px 6px rgba(0, 0, 0, 0.5); }
  input[type="range"]::-moz-range-thumb { width: 26px; height: 26px; border: 0; border-radius: 50%; background: #fff; box-shadow: 0 1px 6px rgba(0, 0, 0, 0.5); }
  input[type="range"]:disabled { opacity: 0.35; cursor: default; }
  input[type="checkbox"] { width: 22px; height: 22px; margin: 0; flex: none; accent-color: var(--accent); }

  .switch { flex: none; width: 58px; height: 44px; padding: 0 4px; }
  .switch i { position: relative; display: block; width: 50px; height: 30px; border-radius: 15px; background: var(--disabled-text-color, #888); transition: background 0.15s; }
  .switch i::after { content: ""; position: absolute; left: 3px; top: 3px; width: 24px; height: 24px; border-radius: 50%; background: #fff; transition: transform 0.15s; }
  .switch[aria-checked="true"] i { background: var(--switch-checked-track-color, var(--accent)); }
  .switch[aria-checked="true"] i::after { transform: translateX(20px); }

  .bar { position: sticky; top: 0; z-index: 4; display: flex; align-items: center; gap: 4px; height: var(--header-height, 56px); padding: 0 12px; background: var(--app-header-background-color, var(--primary-color)); color: var(--app-header-text-color, var(--text-primary-color)); font-size: 20px; }
  .bar button { width: 48px; height: 48px; padding: 12px; }
  .page { position: relative; min-height: calc(100vh - var(--header-height, 56px)); display: flex; flex-direction: column; gap: 26px; max-width: 1320px; margin: 0 auto; padding: 24px clamp(20px, 3vw, 44px) 64px; }
  .back { position: fixed; inset: 0; background: var(--lovelace-background, var(--primary-background-color)); pointer-events: none; }
  .rooms { display: flex; flex-wrap: wrap; gap: 8px; }
  .room { display: flex; align-items: center; gap: 9px; padding: 0 16px 0 12px; font-size: 15px; }
  .room[aria-pressed="true"] { background: var(--accent); color: var(--on-accent); }
  .room span { width: 14px; height: 14px; border-radius: 50%; }
  .head { display: flex; flex-wrap: wrap; align-items: center; gap: 10px 28px; }
  .cols { display: flex; flex-wrap: wrap; gap: 32px 44px; align-items: flex-start; }
  .left { flex: 1 1 340px; min-width: 0; display: flex; flex-direction: column; gap: 26px; }
  .right { flex: 999 1 560px; min-width: 0; display: flex; flex-direction: column; gap: 34px; }

  .wheel { position: relative; width: 94%; max-width: 390px; aspect-ratio: 1; margin: 10px auto; border-radius: 50%; touch-action: none; cursor: crosshair; background: radial-gradient(closest-side, #fff 0%, rgba(255, 255, 255, 0.55) 38%, rgba(255, 255, 255, 0) 100%), conic-gradient(#ff2a2a, #ffe52a, #2aff4d, #2affff, #2a4dff, #ff2aff, #ff2a2a); }
  .pin { position: absolute; width: 40px; height: 40px; padding: 0; transform: translate(-50%, -50%); z-index: 1; border-radius: 50%; border: 3px solid #fff; color: #0c0d11; font-weight: 700; font-size: 15px; touch-action: none; cursor: grab; box-shadow: 0 3px 12px rgba(0, 0, 0, 0.5); }
  .pin.sel { width: 50px; height: 50px; z-index: 3; border-color: #0c0d11; }
  .lamp { padding: 18px 20px; display: flex; flex-direction: column; gap: 6px; }
  .lamp label > span:first-child { flex: none; width: 78px; }
  .lamp label { font-size: 15px; }

  .lamps { padding: 8px; }
  .item { display: flex; align-items: center; gap: 6px; border-radius: 16px; padding: 4px 8px 4px 6px; }
  .item.sel { background: var(--raised); }
  .item > button:first-child { flex: 1; min-width: 0; display: flex; align-items: center; gap: 14px; min-height: 54px; padding: 4px 6px; text-align: left; }
  .dot { flex: none; width: 34px; height: 34px; border-radius: 50%; }
  .item .strong, .pick .strong { display: block; font-size: 15px; overflow-wrap: anywhere; }
  .item .small, .pick .small { display: block; }

  .own { display: grid; grid-template-columns: repeat(auto-fill, minmax(136px, 1fr)); gap: 10px; }
  .own button { text-align: left; border: 3px solid transparent; padding: 10px 12px; }
  .own button[aria-pressed="true"] { border-color: var(--accent); }
  .bars { display: flex; align-items: flex-end; gap: 3px; height: 34px; }
  .bars span { flex: 1; min-width: 0; border-radius: 4px; }
  .own .strong { display: block; margin-top: 8px; font-size: 14px; overflow-wrap: anywhere; }

  .pace { padding: 10px 16px 6px; }
  .pace label { display: block; }
  .find { display: flex; flex-wrap: wrap; gap: 10px; }
  .find .field { height: 48px; border: 0; background: var(--card); }
  .find input { flex: 3 1 200px; width: auto; min-width: 0; }
  .find select { flex: 1 1 150px; width: auto; min-width: 0; }
  .now { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 14px; padding: 10px 14px; }
  .dots { display: flex; padding-left: 8px; }
  .dots span { width: 28px; height: 28px; margin-left: -8px; border-radius: 50%; }
  h3 { margin: 6px 0 9px; font-size: 13px; letter-spacing: 0.09em; text-transform: uppercase; color: var(--soft); }
  h3 span { letter-spacing: 0; text-transform: none; font-weight: 400; }
  .tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(112px, 1fr)); gap: 9px; }
  .tile { position: relative; height: 62px; padding: 0; border-radius: 13px; overflow: hidden; text-align: left; }
  .tile[aria-pressed="true"] { box-shadow: 0 0 0 3px var(--accent); }
  .tile svg { position: absolute; inset: 0; width: 100%; height: 100%; }
  .tile b { position: absolute; inset: auto 0 0 0; padding: 18px 6px 6px 9px; background: linear-gradient(180deg, rgba(0, 0, 0, 0), rgba(0, 0, 0, 0.7)); color: #fff; font-weight: 500; font-size: 13px; line-height: 15px; overflow-wrap: anywhere; text-shadow: 0 1px 3px rgba(0, 0, 0, 0.8); }
  .tile em { position: absolute; left: 8px; top: 6px; padding: 1px 6px; border-radius: 8px; background: rgba(0, 0, 0, 0.6); color: #fff; font-size: 11px; font-style: normal; }
  @media (hover: hover) { .tile:hover, .own button:hover { filter: brightness(1.12); } }
  .tile:active { transform: scale(0.97); }

  .tabs { position: sticky; bottom: max(12px, env(safe-area-inset-bottom)); z-index: 3; margin: auto auto 0; width: 100%; max-width: 460px; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 6px; padding: 7px; border-radius: 30px; background: var(--solid); box-shadow: 0 2px 16px rgba(0, 0, 0, 0.35); }
  .tabs button { min-height: 54px; border-radius: 23px; color: var(--soft); font-weight: 500; font-size: 13px; }
  .tabs button[aria-pressed="true"] { color: var(--accent); }
  .tabs svg { display: block; margin: 0 auto 3px; }

  .toast { position: fixed; z-index: 8; bottom: 24px; left: var(--ls-left, 0); width: var(--ls-width, 100%); display: flex; justify-content: center; pointer-events: none; }
  .toast > div { pointer-events: auto; max-width: calc(100% - 32px); display: flex; align-items: center; gap: 10px; padding: 8px 8px 8px 20px; border-radius: 20px; background: var(--solid); font-size: 15px; box-shadow: 0 6px 30px rgba(0, 0, 0, 0.5); }
  .toast button { flex: none; min-height: 44px; }

  dialog { width: 100%; max-width: 640px; max-height: 86%; padding: 0; border: 0; border-radius: var(--radius); overflow: hidden; background: var(--solid); color: var(--text); }
  dialog[open] { display: flex; flex-direction: column; }
  dialog::backdrop { background: rgba(0, 0, 0, 0.6); }
  dialog header { padding: 22px 22px 12px; }
  dialog header .muted { margin-top: 6px; }
  dialog main { flex: 1 1 auto; min-height: 0; overflow-y: auto; padding: 6px 22px 18px; display: flex; flex-direction: column; gap: 12px; }
  dialog footer { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 10px; padding: 14px 22px 20px; border-top: 1px solid var(--track); }
  .pick { display: flex; align-items: center; gap: 14px; min-height: 60px; padding: 8px 16px; border-radius: 18px; background: var(--raised); text-align: left; }
  .chips { display: flex; flex-wrap: wrap; gap: 8px; }
  .chips .pill { font-size: 15px; }
  .chips [aria-pressed="true"] { background: var(--accent); color: var(--on-accent); }
  .ask { padding: 16px; border-radius: 20px; background: var(--raised); display: flex; flex-direction: column; gap: 12px; }
  .ask .bars { flex: none; width: 45%; max-width: 230px; height: 48px; }
  .opt { min-width: 48px; height: 48px; padding: 0; border-radius: 24px; font-weight: 500; font-size: 14px; border: 3px solid var(--solid); box-shadow: 0 0 0 1px var(--track); }
  .opt.txt { padding: 0 14px; }
  .opt[aria-pressed="true"] { box-shadow: 0 0 0 3px var(--text); }
  .checks { display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 2px 18px; }
  .checks label { display: flex; align-items: center; gap: 12px; min-height: 50px; cursor: pointer; }
  .checks .dot { width: 26px; height: 26px; }

  .mobile h1 { font-size: 26px; }
  .mobile.page { padding: 16px 16px 16px; gap: 18px; }
  .mobile .rooms { flex-wrap: nowrap; overflow-x: auto; margin: 0 -16px; padding: 2px 16px; scrollbar-width: none; }
  .mobile .rooms::-webkit-scrollbar { display: none; }
  .mobile .wheel { width: 82%; }
  .mobile .left, .mobile .right { flex: 1 1 100%; }
  .mobile .own, .mobile .tiles { grid-template-columns: repeat(auto-fill, minmax(104px, 1fr)); }
  .mobile ~ .toast { bottom: 100px; }
  @media (max-width: 600px) {
    dialog { max-width: 100%; max-height: 92%; margin: auto 0 0; border-radius: 20px 20px 0 0; }
    dialog footer { padding-bottom: max(20px, env(safe-area-inset-bottom)); }
  }
  ha-card { padding: 16px; }
  ha-card .tiles, ha-card .own { grid-template-columns: repeat(auto-fill, minmax(100px, 1fr)); }
  ha-card h2 { font-size: 20px; }
  ha-card .pill { background: var(--raised); }
  ha-card .own button, ha-card .box, ha-card .find .field { background: var(--raised); }
  ha-card .main { background: var(--accent); }
  @media (prefers-reduced-motion: reduce) { * { transition: none !important; } }
`;
