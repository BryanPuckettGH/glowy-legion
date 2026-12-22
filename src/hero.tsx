import { useEffect, useRef, useState } from "react";
import { api, type Frame, type State } from "./api";
import { movieName, poster } from "./movies";
import { Shell, shapeOf } from "./shapes";
import { T } from "./strings";

const EVERY_MS = 130;
const BARS = 15;
const DARK = "#3b3b42";
const RAINBOW = ["#ff3b4e", "#ffd23c", "#3ce06a", "#38c8ff", "#8b5cf6", "#f04fb0"];
const NAMES: Record<string, string> = Object.fromEntries([...T.looks, ...T.reacts.map(([id, name]) => [id, name])]);

/** What the lights do, in a few words, and what is worth knowing about it. */
function words(state: State, f: Frame): [string, string] {
  if (f.why === "off") return T.status.off;
  if (f.listening) return T.status[f.listening];
  if (f.why !== "on") return T.status[f.why];
  const { lights } = state;
  if (lights.mode === "dark") return T.status.charging;       // off, but charging is shown
  const id = lights.mode === "react" ? lights.react : lights.look;
  return [NAMES[id] ?? "", ""];
}

const OFF = "#000000";
const lit = (c: string) => c !== OFF;

function Stick({ at: [x, y], color, spin }: { at: [number, number]; color: string; spin: boolean }) {
  const on = lit(color);
  return (
    <g>
      {on && <circle className="lit" cx={x} cy={y} r="14" fill="none" stroke={spin ? "url(#gl-rainbow)" : color} strokeWidth="9" opacity=".55" filter="url(#gl-blur)" />}
      <circle className="lit" cx={x} cy={y} r="13" fill="#0a0a0c" stroke={on ? (spin ? "url(#gl-rainbow)" : color) : DARK} strokeWidth="3.4">
        {spin && on && <animateTransform attributeName="transform" type="rotate" from={`0 ${x} ${y}`} to={`360 ${x} ${y}`} dur="2.5s" repeatCount="indefinite" />}
      </circle>
      <circle cx={x} cy={y} r="8" fill="url(#gl-cap)" stroke="#3b3b42" />
    </g>
  );
}

/** How full a controller is, with its battery drawn next to it. */
function Cell({ side, cell }: { side: "left" | "right"; cell: { pct: number; loose: boolean } | undefined }) {
  if (!cell) return <span className="gl-cell" />;
  const color = !cell.loose ? "#7ee08a" : cell.pct <= 15 ? "#ff6b6b" : undefined;
  return (
    <span className={`gl-cell ${side}`} style={{ color }} aria-label={T.controller.level(side, cell.pct, !cell.loose)}>
      <svg width="20" height="10" viewBox="0 0 20 10">
        <rect x=".6" y=".6" width="16.4" height="8.8" rx="2.4" fill="none" stroke="currentColor" strokeOpacity=".75" strokeWidth="1.2" />
        <rect x="18" y="3" width="1.6" height="4" rx=".8" fill="currentColor" opacity=".75" />
        <rect x="2.2" y="2.2" width={(13.2 * Math.max(8, cell.pct)) / 100} height="5.6" rx="1.2" fill="currentColor" />
        {!cell.loose && <path d="M10 .2 L6 5.6 H8.6 L7.6 9.8 L12 4.2 H9.2 Z" fill="#fff" stroke="#130d1c" strokeWidth=".8" />}
      </svg>
      {cell.pct}%
    </span>
  );
}

/** The handheld at the top. Without lights its screen shows the startup movie instead. */
export function Hero({ state }: { state: State }) {
  const { lights, can, device } = state;
  const shape = shapeOf(device);
  const [frame, setFrame] = useState(state.frame);
  const heard = useRef<number[]>(Array(BARS).fill(0));
  useEffect(() => {
    if (!can.lights) return;
    let alive = true;
    let timer: ReturnType<typeof setTimeout>;
    const look = async () => {
      try {
        const f = await api.getFrame();
        if (!alive) return;
        heard.current = [...heard.current.slice(1), f.heard];
        setFrame(f);
      } catch {
        /* the next one may work */
      }
      if (alive) timer = setTimeout(look, EVERY_MS);
    };
    void look();
    return () => {
      alive = false;
      clearTimeout(timer);
    };
  }, [can.lights]);

  let title: string, text: string, value: string | false = false;
  let problem: string | null = null;
  if (!state.supported) [title, text] = [device.name ?? T.unknown.nameless, T.unknown.safe];
  else if (!can.lights) {
    title = state.movie === "steam" ? T.movies.title : movieName(state.movie);
    text = can.missing ? T.status.missing[0] : state.movie === "steam" ? T.status.movie[0] : T.status.movie[1];
  } else {
    [title, text] = words(state, frame);
    // Battery and heat also say the number that the color stands for.
    const shows = frame.why === "on" && lights.mode === "react" ? lights.react : "";
    value = title === T.status.charging[0] || shows === "battery" ? frame.pct !== null && `${frame.pct}%` : shows === "temperature" && frame.temp !== null && `${frame.temp}°C`;
    problem = frame.problem && (frame.problem === "no_lights" && can.detach ? T.problems.detached : T.problems[frame.problem] ?? T.problems.error);
  }
  const picture = !can.lights && state.supported ? poster(state.movie) : null;
  // The newest sound is in the middle and runs outwards, like the music players of old.
  const bars = Array.from({ length: BARS }, (_, i) => heard.current[BARS - 1 - Math.abs(i - (BARS - 1) / 2)]);
  const [x, y, w, h] = shape.screen;
  const cells = frame.cells && (frame.cells.left || frame.cells.right) ? frame.cells : null;
  const dark = !can.lights || frame.problem === "no_lights" || frame.problem === "only_blue";      // the picture shows what the sticks show
  return (
    <div className="gl-hero">
      <div className="gl-go">
        <svg viewBox="0 0 300 116">
          <defs>
            <filter id="gl-blur" x="-100%" y="-100%" width="300%" height="300%">
              <feGaussianBlur stdDeviation="6" />
            </filter>
            <linearGradient id="gl-shell" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stopColor="#1d1d20" />
              <stop offset="1" stopColor="#0c0c0e" />
            </linearGradient>
            <radialGradient id="gl-cap">
              <stop offset="0" stopColor="#101012" />
              <stop offset="1" stopColor="#232327" />
            </radialGradient>
            <linearGradient id="gl-rainbow" x1="0" y1="0" x2="1" y2="1">
              {RAINBOW.map((c, i) => <stop key={c} offset={i / 5} stopColor={c} />)}
            </linearGradient>
          </defs>
          <Shell shape={shape} />
          <Stick at={shape.left} color={dark ? OFF : frame.left} spin={frame.spin && !dark} />
          <Stick at={shape.right} color={dark ? OFF : frame.right} spin={frame.spin && !dark} />
        </svg>
        <div className="gl-screen" style={{ left: `${x / 3}%`, width: `${w / 3}%`, top: `${y / 1.16}%`, height: `${h / 1.16}%` }}>
          {picture && <div className="gl-screen-movie">{picture}</div>}
          {frame.listening && (
            <div className="gl-bars">
              {bars.map((v, i) => <i key={i} style={{ height: 3 + 21 * v }} />)}
            </div>
          )}
          <b>{title}</b>
          {value && <span className="gl-value">{value}</span>}
        </div>
      </div>
      {(problem || text || cells) && (
        <div className="gl-under">
          {cells && <Cell side="left" cell={cells.left} />}
          <div className={`gl-status${problem ? " warn" : ""}`}>{problem || text}</div>
          {cells && <Cell side="right" cell={cells.right} />}
        </div>
      )}
    </div>
  );
}
