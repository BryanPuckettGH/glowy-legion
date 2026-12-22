// Shared with Steamy Legion. Derived from Legion of Fans, Copyright (c) 2026 marcodifatta, BSD-3-Clause.
// The Quick Access Menu is its own window/document, so a <style> injected into the
// main Steam document never reaches it. Render the stylesheet inside our content
// instead: it then lives in whichever document the panel is shown in.

export const ACCENT = "#c58af0"; // between the violet and the pink of the logo
export const ACCENT_SOFT = "rgba(197, 138, 240, 0.17)";
export const TEXT_DIM = "rgba(255, 255, 255, 0.62)";
export const TEXT_FAINT = "rgba(255, 255, 255, 0.42)";
export const CARD_BG = "rgba(255, 255, 255, 0.045)";
export const CARD_BORDER = "rgba(255, 255, 255, 0.08)";

const CSS = `
.gl { --accent: ${ACCENT}; --accent-soft: ${ACCENT_SOFT}; color: #fff; }

.gl-card { background: ${CARD_BG}; border: 1px solid ${CARD_BORDER}; border-radius: 10px; padding: 10px 12px; box-sizing: border-box; width: 100%; }
.gl-chip { display: inline-flex; align-items: center; gap: 6px; font-size: 12px; color: var(--accent); background: var(--accent-soft); padding: 3px 10px; border-radius: 999px; font-weight: 600; }

.gl-metric { display: flex; flex-direction: column; gap: 2px; }
.gl-metric-label { display: flex; align-items: center; gap: 6px; font-size: 11px; letter-spacing: 0.06em; text-transform: uppercase; color: ${TEXT_DIM}; }


.gl-sec { margin-top: 8px; }
.gl-sec-head { display: flex; align-items: center; justify-content: space-between; padding: 10px 12px; border-radius: 10px; background: ${CARD_BG}; border: 1px solid ${CARD_BORDER}; font-size: 14px; font-weight: 600; }
.gl-sec-head.gpfocus, .gl-sec-head:hover { background: var(--accent-soft); border-color: var(--accent); }
.gl-sec-title { display: flex; align-items: center; gap: 8px; }
.gl-sec-hint { font-size: 12px; color: ${TEXT_DIM}; font-weight: 500; display: flex; align-items: center; gap: 6px; }
.gl-sec-body { padding: 6px 2px 2px; }

.gl-tabs { display: grid; grid-template-columns: repeat(3, 1fr); gap: 4px; padding: 4px; margin: 6px 0; border-radius: 10px; background: ${CARD_BG}; border: 1px solid ${CARD_BORDER}; }
.gl-tab { padding: 8px 2px; border-radius: 7px; text-align: center; font-size: 13px; font-weight: 600; color: ${TEXT_DIM}; }
.gl-tab.on { background: var(--accent); color: #1a0e26; }
.gl-tab.gpfocus, .gl-tab:hover { outline: 2px solid #fff; }

.gl-two { grid-template-columns: 1fr 1fr; }
.gl-four { grid-template-columns: repeat(4, 1fr); }
.gl-four .gl-tab { font-size: 12px; }

.gl-credit { margin-top: 10px; padding: 10px; border-radius: 10px; text-align: center; font-size: 13px; font-weight: 600; border-top: 1px solid ${CARD_BORDER}; }
.gl-credit small { display: block; margin-top: 2px; font-size: 11px; font-weight: 400; color: var(--accent); }
.gl-credit.gpfocus, .gl-credit:hover { outline: 2px solid #fff; }

.gl-credit-card { display: flex; align-items: center; justify-content: center; gap: 12px; text-align: left; background: ${CARD_BG}; border: 1px solid ${CARD_BORDER}; }

/* A pop-up must fit the screen of a handheld: long ones scroll inside. */
.gl-scroll { max-height: 62vh; overflow-y: auto; padding: 3px; }
/* While there is more below, the bottom edge fades. Without anything to scroll nothing happens. */
@property --gl-more { syntax: "<length>"; inherits: false; initial-value: 0px; }
@keyframes gl-more { from { --gl-more: 30px; } to { --gl-more: 0px; } }
@supports (animation-timeline: scroll(self)) {
  .gl-scroll { mask-image: linear-gradient(#000 calc(100% - var(--gl-more)), rgba(0,0,0,.12)); animation: gl-more linear both; animation-timeline: scroll(self); animation-range: calc(100% - 30px) 100%; }
}
.gl-picks { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 8px; }
.gl-pick { display: flex; align-items: center; gap: 10px; padding: 10px 12px; border-radius: 10px; background: ${CARD_BG}; border: 1px solid ${CARD_BORDER}; font-size: 14px; font-weight: 600; }
.gl-pick small { display: block; margin-top: 2px; font-size: 12px; font-weight: 400; line-height: 1.35; color: ${TEXT_DIM}; }
.gl-pick-icon { display: inline-flex; color: ${TEXT_DIM}; font-size: 17px; flex: none; }
.gl-pick-text { flex: 1; min-width: 0; }
.gl-pick-check { width: 12px; flex: none; }
.gl-pick.on { background: var(--accent-soft); border-color: var(--accent); }
.gl-pick.on .gl-pick-icon { color: var(--accent); }
.gl-pick.gpfocus, .gl-pick:hover { outline: 2px solid #fff; }

/* Kid Mode. Locked controls only look locked here: the backend refuses the change. */
.gl-kid { display: flex; align-items: center; gap: 12px; margin: 4px 0 10px; padding: 11px 13px; border-radius: 10px; font-size: 15px; font-weight: 700; background: rgba(255,200,87,.14); border: 1px solid rgba(255,200,87,.6); color: #ffd98a; }
.gl-kid small { display: block; margin-top: 1px; font-size: 12px; font-weight: 400; color: rgba(255,255,255,.78); }
.gl-kid.open { background: var(--accent-soft); border-color: var(--accent); color: var(--accent); }
.gl-kid.gpfocus, .gl-kid:hover { outline: 2px solid #fff; }
.gl-locked { opacity: .42; filter: grayscale(1); }
.gl-dots { display: flex; justify-content: center; gap: 10px; margin: 14px 0; }
.gl-dots span { width: 26px; height: 30px; display: flex; align-items: center; justify-content: center; border-bottom: 3px solid rgba(255,255,255,.3); font-size: 22px; font-weight: 700; }
.gl-dots span.on { border-color: var(--accent); background: var(--accent-soft); border-radius: 6px 6px 0 0; }
.gl-pad { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; max-width: 300px; margin: 0 auto 10px; }
.gl-pad .gl-press { padding: 11px 6px; font-size: 18px; display: flex; align-items: center; justify-content: center; }

.gl-about-top { display: flex; align-items: center; gap: 16px; }
.gl-about-name { font-size: 24px; font-weight: 700; line-height: 1.2; margin-bottom: 4px; }
.gl-about-list { display: flex; flex-direction: column; gap: 10px; margin: 18px 0 14px; }
.gl-about-point { display: flex; align-items: flex-start; gap: 12px; font-size: 14px; font-weight: 600; }
.gl-about-point > span { display: inline-flex; padding: 8px; border-radius: 9px; background: var(--accent-soft); color: var(--accent); font-size: 15px; flex: none; }
.gl-about-point small { display: block; margin-top: 1px; font-size: 12px; font-weight: 400; line-height: 1.35; color: ${TEXT_DIM}; }

.gl-mic { display: flex; align-items: center; gap: 14px; margin: 22px 0 14px; }
.gl-mic > div { flex: 1; height: 18px; border-radius: 999px; overflow: hidden; background: ${CARD_BG}; border: 1px solid ${CARD_BORDER}; }
.gl-mic span { display: block; height: 100%; border-radius: 999px; background: var(--accent); transition: width .1s linear; }
.gl-group { margin-top: 14px; padding: 4px 2px; font-size: 12px; font-weight: 700; letter-spacing: .05em; text-transform: uppercase; color: var(--accent); border-bottom: 1px solid var(--accent-soft); }

.gl-buttons { display: flex; align-items: center; gap: 8px; margin: 10px 0; }
.gl-press { flex: 1; padding: 9px 6px; border-radius: 8px; text-align: center; font-size: 14px; font-weight: 600; background: rgba(255,255,255,.1); }
.gl-press.on { background: var(--accent); color: #1a0e26; }
.gl-press.gpfocus, .gl-press:hover { outline: 2px solid #fff; }

.gl-line { height: 1px; background: rgba(255,255,255,.22); margin: 16px 0 10px; }

.gl-modes { display: flex; flex-direction: column; gap: 6px; padding: 6px 0; width: 100%; }
.gl-mode { display: flex; align-items: center; gap: 4px; padding: 8px 12px; border-radius: 10px; background: ${CARD_BG}; border: 1px solid ${CARD_BORDER}; font-size: 14px; font-weight: 600; }
.gl-mode small { display: block; font-size: 11px; font-weight: 400; color: ${TEXT_DIM}; }
.gl-mode.on { background: var(--accent-soft); border-color: var(--accent); }
.gl-mode.gpfocus, .gl-mode:hover { outline: 2px solid #fff; }
.gl-note { font-size: 12px; color: ${TEXT_DIM}; line-height: 1.4; }

/* Something new, with what to do about it */
.gl-first { margin: 2px 0 8px; padding: 11px 13px 3px; border-radius: 10px; font-size: 12px; line-height: 1.4; background: var(--accent-soft); border: 1px solid var(--accent); }
.gl-first b { display: flex; align-items: center; gap: 7px; margin-bottom: 4px; font-size: 14px; }
.gl-first span { display: block; color: rgba(255,255,255,.78); }

/* The drawn handheld at the top */
.gl-hero { position: relative; margin: 4px 0 8px; border-radius: 14px; background: radial-gradient(120% 90% at 50% 0%, #241934 0%, #130d1c 70%); border: 1px solid ${CARD_BORDER}; overflow: hidden; }
.gl-go { position: relative; }
.gl-go svg { display: block; width: 100%; }
.gl-hero circle.lit { transition: stroke .13s linear; }
.gl-screen { position: absolute; box-sizing: border-box; padding: 0 6px; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; gap: 3px; }
.gl-screen b { font-size: 14px; line-height: 1.15; }
.gl-screen > * { position: relative; }
.gl-screen-movie { position: absolute; inset: 0; overflow: hidden; border-radius: 2px; }
.gl-screen-movie svg { display: block; width: 100%; height: 100%; }
.gl-screen-movie ~ b { align-self: stretch; margin-top: auto; padding: 14px 4px 5px; background: linear-gradient(transparent, rgba(0,0,0,.85)); font-size: 12px; }
.gl-value { font-size: 20px; font-weight: 700; color: var(--accent); }
.gl-bars { display: flex; align-items: center; gap: 2px; height: 24px; }
.gl-bars i { width: 4px; border-radius: 2px; background: linear-gradient(#f472b6, #a78bfa); transition: height .1s linear; }
.gl-under { display: flex; align-items: center; gap: 6px; padding: 0 12px 10px; }
.gl-cell { flex: none; display: inline-flex; align-items: center; gap: 5px; min-width: 50px; font-size: 12px; font-weight: 600; color: ${TEXT_DIM}; }
.gl-cell.right { flex-direction: row-reverse; }
.gl-status { flex: 1; text-align: center; font-size: 12px; line-height: 1.35; color: ${TEXT_DIM}; }
.gl-status.warn { color: #ffb86b; }

/* Little rings that show what a look does */
.gl-looks { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; margin: 8px 0; }
.gl-looks.gl-two { grid-template-columns: 1fr 1fr; }
.gl-look { display: flex; flex-direction: column; align-items: center; gap: 6px; padding: 10px 2px 8px; border-radius: 10px; background: ${CARD_BG}; border: 1px solid ${CARD_BORDER}; font-size: 12px; font-weight: 600; text-align: center; }
.gl-look.on { background: var(--accent-soft); border-color: var(--accent); }
.gl-look.gpfocus, .gl-look:hover { outline: 2px solid #fff; }
.gl-ring { position: relative; width: 34px; height: 34px; filter: drop-shadow(0 0 5px var(--glow)); }
.gl-ring i, .gl-ring i::after { position: absolute; inset: 0; border-radius: 50%; }
.gl-ring i { background: var(--c1); -webkit-mask: radial-gradient(farthest-side, transparent 60%, #000 64%); mask: radial-gradient(farthest-side, transparent 60%, #000 64%); }
.gl-ring i::after { content: ""; display: none; }
@keyframes gl-turn { to { transform: rotate(360deg); } }
@keyframes gl-breathe { 50% { opacity: .15; } }
@keyframes gl-hue { to { filter: hue-rotate(360deg); } }
@keyframes gl-beat { 0%, 45%, 100% { opacity: .2; } 10% { opacity: 1; } 18% { opacity: .35; } 28% { opacity: .8; } }
@keyframes gl-flicker { 0%, 100% { opacity: .75; } 22% { opacity: 1; } 41% { opacity: .6; } 63% { opacity: .95; } 80% { opacity: .7; } }
@keyframes gl-twinkle { 0%, 100% { opacity: .15; } 50% { opacity: 1; } }
@keyframes gl-storm { 0%, 70%, 100% { opacity: 0; } 74% { opacity: .9; } }
.gl-ring.breathe i { animation: gl-breathe 3s ease-in-out infinite; }
.gl-ring.duo i::after { display: block; background: var(--c2); animation: gl-twinkle 4s ease-in-out infinite; }
.gl-ring.cycle i { background: #ff3b4e; animation: gl-hue 7s linear infinite; }
.gl-ring.spin i { background: conic-gradient(#ff3b4e, #ffd23c, #3ce06a, #38c8ff, #8b5cf6, #f04fb0, #ff3b4e); animation: gl-turn 3s linear infinite; }
.gl-ring.heartbeat i { animation: gl-beat 1.6s linear infinite; }
.gl-ring.fire i { background: conic-gradient(#ff4a0a, #ffb52e, #ff5a0a, #ffc94a, #ff4a0a); animation: gl-flicker 1.3s linear infinite; }
.gl-ring.ocean i { background: conic-gradient(#0a34c8, #0a9af2, #3cf5e0, #0a7ae8, #0a34c8); animation: gl-turn 9s linear infinite; }
.gl-ring.aurora i { background: conic-gradient(#12f27a, #0ac8d8, #a53cff, #12c8a0, #12f27a); animation: gl-turn 11s linear infinite; }
.gl-ring.stars i { animation: gl-twinkle 2.6s ease-in-out infinite; }
.gl-ring.stars i::after { display: none; }
.gl-ring.storm i { background: #2b3aa8; }
.gl-ring.storm i::after { display: block; background: #dfe6ff; animation: gl-storm 5s linear infinite; }
.gl-ring.party i { background: #ff3b9e; animation: gl-hue 4s steps(6) infinite; }

@media (prefers-reduced-motion: reduce) { .gl-ring i, .gl-ring i::after { animation: none !important; } }

/* What a reaction does, as a little show */
.gl-demo { display: flex; align-items: center; gap: 12px; margin: 2px 0 8px; padding: 10px 12px; border-radius: 10px; background: ${CARD_BG}; border: 1px solid ${CARD_BORDER}; font-size: 13px; line-height: 1.4; }
.gl-demo > div { flex: none; width: 84px; display: flex; flex-direction: column; align-items: center; gap: 6px; text-align: center; }
.gl-demo b { font-size: 11px; line-height: 1.2; min-height: 26px; }
.gl-demo .gl-ring i { transition: background-color .25s linear; }

/* Steps: from here on, this color */
.gl-steps { margin: 6px 0; }
.gl-step { display: flex; align-items: center; gap: 8px; margin-top: 7px; font-size: 13px; }
.gl-step .gl-press { flex: none; min-width: 20px; padding: 8px 11px; display: flex; align-items: center; justify-content: center; gap: 8px; font-size: 13px; }
.gl-step i { width: 18px; height: 18px; border-radius: 50%; border: 1px solid rgba(255,255,255,.4); }
.gl-step b { min-width: 54px; text-align: center; font-variant-numeric: tabular-nums; }
.gl-step .gl-press:last-child:nth-child(6) { margin-left: auto; }

.gl-how { margin: 14px 0 0; padding: 0; list-style: none; counter-reset: n; display: grid; gap: 9px; }
.gl-how li { counter-increment: n; display: flex; gap: 10px; font-size: 13px; line-height: 1.4; }
.gl-how li::before { content: counter(n); flex: none; width: 20px; height: 20px; border-radius: 50%; text-align: center; line-height: 20px; font-size: 11px; font-weight: 700; background: var(--accent-soft); color: var(--accent); }

/* Colors */
.gl-colors { display: grid; grid-template-columns: repeat(8, 1fr); gap: 6px; margin: 6px 0 10px; }
.gl-scroll .gl-colors { grid-template-columns: repeat(8, 32px); gap: 12px; }
.gl-swatch { aspect-ratio: 1; border-radius: 50%; border: 2px solid rgba(255,255,255,.14); box-sizing: border-box; display: flex; align-items: center; justify-content: center; }
.gl-swatch.on { border-color: #fff; box-shadow: 0 0 9px var(--c); }
.gl-swatch.gpfocus, .gl-swatch:hover { outline: 2px solid #fff; outline-offset: 2px; }
.gl-swatch.more { background: conic-gradient(#ff3b4e, #ffd23c, #3ce06a, #38c8ff, #8b5cf6, #f04fb0, #ff3b4e); color: #fff; font-size: 11px; }
.gl-swatch.more span { display: inline-flex; padding: 4px; border-radius: 50%; background: rgba(0,0,0,.55); }
.gl-picker { display: flex; align-items: center; gap: 20px; }
.gl-picker .gl-ring { width: 96px; height: 96px; flex: none; margin: 8px; filter: drop-shadow(0 0 16px var(--glow)); }
.gl-scroll .gl-picker .gl-colors { flex: 1; gap: 10px; grid-template-columns: repeat(8, 1fr); }
.gl-track { position: relative; flex: 5; height: 30px; border-radius: 15px; touch-action: none; }
.gl-track i { position: absolute; top: -3px; width: 12px; height: 36px; margin-left: -6px; border-radius: 6px; border: 3px solid #fff; box-sizing: border-box; box-shadow: 0 0 6px #000a; pointer-events: none; }

/* Rows that open something */
.gl-item { display: flex; align-items: center; gap: 10px; padding: 9px 12px; margin-bottom: 6px; border-radius: 10px; background: ${CARD_BG}; border: 1px solid ${CARD_BORDER}; font-size: 14px; font-weight: 600; }
.gl-item small { display: block; margin-top: 1px; font-size: 11px; font-weight: 400; color: ${TEXT_DIM}; }
.gl-item > span.grow { flex: 1; min-width: 0; }
.gl-item.on { background: var(--accent-soft); border-color: var(--accent); }
.gl-item.gpfocus, .gl-item:hover { outline: 2px solid #fff; }
.gl-key { min-width: 30px; padding: 5px 0; border-radius: 7px; text-align: center; font-size: 13px; font-weight: 700; background: rgba(255,255,255,.12); }
.gl-key.set { background: linear-gradient(135deg, #a78bfa, #f472b6); color: #1a0e26; }
.gl-jobs { display: grid; grid-template-columns: repeat(6, 1fr); gap: 7px; margin: 6px 0 10px; }
.gl-jobs .gl-press { flex: none; }
.gl-poster { width: 54px; height: 34px; border-radius: 6px; flex: none; overflow: hidden; display: flex; align-items: center; justify-content: center; background: #1b1226; color: ${TEXT_DIM}; }
.gl-video { display: block; width: min(100%, 73vh); margin: 0 auto; aspect-ratio: 16 / 10; border-radius: 10px; background: #000; object-fit: contain; }
.gl-phone { display: flex; align-items: flex-start; gap: 22px; margin-top: 6px; }
.gl-qr { flex: none; width: 190px; height: 190px; padding: 12px; box-sizing: border-box; border-radius: 12px; background: #fff; }
.gl-qr svg { display: block; width: 100%; height: 100%; }
.gl-address { margin-top: 4px; font-size: 15px; font-weight: 700; word-break: break-all; color: #fff; }
.gl-address.small { font-size: 12px; font-weight: 600; }
.gl-progress { height: 8px; border-radius: 4px; background: rgba(255,255,255,.12); overflow: hidden; margin: 14px 0 6px; }
.gl-progress > div { height: 100%; background: linear-gradient(90deg, #a78bfa, #f472b6); transition: width .3s; }
.gl-big { font-size: 17px; font-weight: 700; }
.gl-show { display: flex; align-items: center; justify-content: center; gap: 60px; min-height: 62px; margin: 8px 0; font-size: 34px; color: ${TEXT_DIM}; }
.gl-show .now { color: var(--accent); animation: gl-shake .12s linear infinite; }
@keyframes gl-shake { 0% { transform: translateX(-2px) rotate(-3deg); } 50% { transform: translateX(2px) rotate(3deg); } 100% { transform: translateX(-2px) rotate(-3deg); } }
.gl-came { display: inline-flex; padding: 16px; border-radius: 50%; border: 2px dashed rgba(255,255,255,.3); color: transparent; }
.gl-came.on { border: 2px solid #7ee08a; color: #7ee08a; background: rgba(126,224,138,.14); }
.gl-result { display: flex; align-items: center; gap: 12px; padding: 9px 12px; margin-bottom: 6px; border-radius: 10px; background: ${CARD_BG}; border: 1px solid ${CARD_BORDER}; font-size: 14px; font-weight: 600; }
.gl-result span { flex: 1; }
.gl-result small { font-size: 13px; font-weight: 400; color: ${TEXT_DIM}; }
.gl-say { font-size: 14px; line-height: 1.45; }
.gl-answer { min-height: 24px; margin-bottom: 8px; font-size: 15px; text-align: center; }
.gl-clip { display: inline-block; max-width: 105px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; vertical-align: bottom; }
.gl-favorites { display: grid; grid-template-columns: repeat(6, 1fr); gap: 6px; margin: 6px 0 4px; }
.gl-favorite { display: flex; align-items: center; justify-content: center; aspect-ratio: 1; border-radius: 10px; background: ${CARD_BG}; border: 1px solid ${CARD_BORDER}; }
.gl-preview { display: inline-flex; align-items: center; justify-content: center; width: 26px; height: 26px; }
.gl-preview .gl-ring { width: 26px; height: 26px; }
.gl-preview-icon { display: inline-flex; font-size: 18px; }
.gl-favorite.on { background: var(--accent-soft); border-color: var(--accent); }
.gl-favorite.gpfocus, .gl-favorite:hover { outline: 2px solid #fff; }
.gl-links { display: grid; grid-auto-flow: column; grid-auto-columns: 1fr; gap: 6px; }
.gl-links svg { vertical-align: -1px; margin-right: 3px; }
.gl-links .gl-link { background: ${CARD_BG}; border: 1px solid ${CARD_BORDER}; border-radius: 10px; color: #fff; }
.gl-links small { color: ${TEXT_DIM}; margin-top: 2px; line-height: 1.3; }
.gl-kept svg { color: #ffd23c; }
.gl-link { padding: 8px; border-radius: 8px; text-align: center; font-size: 13px; font-weight: 600; color: ${TEXT_DIM}; }
.gl-link small { display: block; font-size: 11px; font-weight: 400; }
.gl-link.gpfocus, .gl-link:hover { outline: 2px solid #fff; color: #fff; }
`;

export function Styles() {
  return <style>{CSS}</style>;
}
