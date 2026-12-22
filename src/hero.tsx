import { useEffect, useRef, useState } from "react";
import { api, type Frame, type State } from "./api";
import { T } from "./strings";

const EVERY_MS = 130;
const BARS = 15;
const DARK = "#3b3b42";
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

const lit = (c: string) => c !== "#000000";

function Stick({ x, y, color, spin }: { x: number; y: number; color: string; spin: boolean }) {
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

/** A small Legion Go whose sticks shine like the real ones. */
export function Hero({ state }: { state: State }) {
  const [frame, setFrame] = useState(state.frame);
  const heard = useRef<number[]>(Array(BARS).fill(0));
  useEffect(() => {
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
  }, []);
  const { lights } = state;
  const [title, text] = words(state, frame);
  // Battery and heat also say the number that the color stands for.
  const shows = frame.why === "on" && lights.mode === "react" ? lights.react : "";
  const value = title === T.status.charging[0] || shows === "battery" ? frame.pct !== null && `${frame.pct}%` : shows === "temperature" && frame.temp !== null && `${frame.temp}°C`;
  const problem = frame.problem && (T.problems[frame.problem] ?? T.problems.error);
  // The newest sound is in the middle and runs outwards, like the music players of old.
  const bars = Array.from({ length: BARS }, (_, i) => heard.current[BARS - 1 - Math.abs(i - (BARS - 1) / 2)]);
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
              {["#ff3b4e", "#ffd23c", "#3ce06a", "#38c8ff", "#8b5cf6", "#f04fb0"].map((c, i) => (
                <stop key={c} offset={i / 5} stopColor={c} />
              ))}
            </linearGradient>
          </defs>
          {/* Matte black, like the real one: only its edges catch some light. */}
          <g fill="url(#gl-shell)" stroke="#4a4a52">
            <path d="M60 10 H34 C20 10 13 18 13 32 V84 C13 98 20 106 34 106 H60 Z" />
            <path d="M240 10 H266 C280 10 287 18 287 32 V84 C287 98 280 106 266 106 H240 Z" />
            <rect x="62" y="8" width="176" height="100" rx="5" />
          </g>
          <rect x="68" y="14" width="164" height="88" rx="2" fill="#000" />
          <g fill="#3b3b42">
            <rect x="33.5" y="66" width="7" height="21" rx="2" />
            <rect x="26.5" y="73" width="21" height="7" rx="2" />
            <circle cx="263" cy="19" r="3.6" />
            <circle cx="263" cy="35" r="3.6" />
            <circle cx="255" cy="27" r="3.6" />
            <circle cx="271" cy="27" r="3.6" />
          </g>
          <rect x="253" y="81" width="20" height="18" rx="3" fill="#0a0a0c" stroke="#3b3b42" />
          <Stick x={37} y={37} color={frame.left} spin={frame.spin} />
          <Stick x={263} y={59} color={frame.right} spin={frame.spin} />
        </svg>
        <div className="gl-screen">
          {frame.listening && (
            <div className="gl-bars">
              {bars.map((v, i) => (
                <i key={i} style={{ height: 3 + 21 * v }} />
              ))}
            </div>
          )}
          <b>{title}</b>
        {value && <span className="gl-value">{value}</span>}
        </div>
      </div>
      {(problem || text) && <div className={`gl-status${problem ? " warn" : ""}`}>{problem || text}</div>}
    </div>
  );
}
