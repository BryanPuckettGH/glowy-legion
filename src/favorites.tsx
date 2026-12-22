import { Focusable } from "@decky/ui";
import { FaRegStar, FaStar } from "react-icons/fa";
import { api, type Lights, type State } from "./api";
import { ICONS, nameOf } from "./lights";
import { T } from "./strings";
import { Ring, Row, Tap, type Act } from "./ui";

const F = T.favorites;
const MOST = 6;

/** A small picture of what the lights do. */
export const Preview = ({ lights: l }: { lights: Lights }) => (
  <span className="gl-preview" aria-label={nameOf(l)} style={{ opacity: 0.45 + (0.55 * l.brightness) / 100 }}>
    {l.mode === "react" ? <span className="gl-preview-icon" style={{ color: l.color }}>{ICONS[l.react]}</span>
      : <Ring look={l.mode === "look" ? l.look : "solid"} c1={l.mode === "look" ? l.color : "#3a3a40"} c2={l.color2} />}
  </span>
);

/** The lights somebody wants to come back to, one press away. */
export function Favorites({ state, act }: { state: State; act: Act }) {
  if (!state.favorites.length) return null;
  return (
    <Row>
      <div className="gl-metric-label" style={{ paddingTop: 4 }}>{F.title}</div>
      <Focusable className="gl-favorites" flow-children="row">
        {state.favorites.map(({ id, lights: l }) => (
          <Tap key={id} className={`gl-favorite${state.favorite === id ? " on" : ""}`} press={() => void act(() => api.useFavorite(id, state.scope))}>
            <Preview lights={l} />
          </Tap>
        ))}
      </Focusable>
    </Row>
  );
}

/** Keeps what the lights do now, or forgets it again. */
export function Star({ state, act }: { state: State; act: Act }) {
  const kept = state.favorite;
  const full = !kept && state.favorites.length >= MOST;
  return (
    <Tap className={`gl-link${kept ? " gl-kept" : ""}`} press={() => !full && void act(() => (kept ? api.dropFavorite(kept) : api.keepFavorite(state.scope)))}>
      {kept ? <FaStar size={12} /> : <FaRegStar size={12} />} {kept ? F.drop : F.keep}
      <small>{full ? F.full(MOST) : kept ? F.dropHelp : F.keepHelp}</small>
    </Tap>
  );
}
