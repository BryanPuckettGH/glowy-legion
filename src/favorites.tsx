import { Focusable } from "@decky/ui";
import { FaRegStar, FaStar } from "react-icons/fa";
import { api, type State } from "./api";
import { ICONS, nameOf } from "./lights";
import { T } from "./strings";
import { Ring, Row, Tap, type Act } from "./ui";

const F = T.favorites;
const MOST = 6;

/** The lights somebody wants to come back to, one press away. */
export function Favorites({ state, act }: { state: State; act: Act }) {
  if (!state.favorites.length) return null;
  return (
    <Row>
      <div className="gl-metric-label" style={{ paddingTop: 4 }}>{F.title}</div>
      <Focusable className="gl-favorites" flow-children="row">
        {state.favorites.map(({ id, lights: l }) => (
          <Tap key={id} className={`gl-favorite${state.favorite === id ? " on" : ""}`} press={() => void act(() => api.useFavorite(id, state.scope))}>
            <span aria-label={nameOf(l)} style={{ opacity: 0.45 + (0.55 * l.brightness) / 100 }}>
              {l.mode === "react" ? <span className="gl-favorite-icon" style={{ color: l.color }}>{ICONS[l.react]}</span> : <Ring look={l.look} c1={l.color} c2={l.color2} />}
            </span>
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
