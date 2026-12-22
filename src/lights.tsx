import { ConfirmModal, Focusable, showModal } from "@decky/ui";
import { useEffect, type ReactNode } from "react";
import { FaArrowsAlt, FaBatteryThreeQuarters, FaCloudSun, FaGamepad, FaMicrophone, FaMusic, FaPalette, FaThermometerHalf, FaWaveSquare } from "react-icons/fa";
import { api, type Lights, type State } from "./api";
import { ColorRow } from "./color";
import { Demo } from "./demo";
import { hasOptions, MoreOptions, PaintTabs } from "./options";
import { T } from "./strings";
import { ACCENT, Styles } from "./styles";
import { Item, Note, Press, Ring, Row, Slide, Tabs, Tap, Toggle, type Act } from "./ui";

export const ICONS: Record<string, ReactNode> = {
  music: <FaMusic />, mic: <FaMicrophone />, vibration: <FaWaveSquare />, buttons: <FaGamepad />, sticks: <FaArrowsAlt />, daytime: <FaCloudSun />, cover: <FaPalette />,
  battery: <FaBatteryThreeQuarters />, temperature: <FaThermometerHalf />,
};
const NAMES: Record<string, string> = Object.fromEntries([...T.looks, ...T.reacts]);
export const nameOf = (l: Lights) => (l.mode === "dark" ? T.status.dark[0] : l.mode ? NAMES[l.mode === "react" ? l.react : l.look] : T.main.leave) ?? "";
const ONE = ["solid", "breathe", "duo", "heartbeat", "stars"];      // looks in a color of one's own
const TWO = ["duo", "stars"];

type Set = (change: Partial<Lights>) => Promise<unknown>;

function SideTest({ closeModal, close, done }: { closeModal?: () => void; close: () => void; done: (different: boolean) => void }) {
  const S = T.sides;
  useEffect(() => {
    void api.sideTest(null).catch((e) => console.error("Glowy Lights: side test failed", e));
  }, []);
  const leave = () => {
    (closeModal ?? close)();
    void api.stopSideTest().catch(() => undefined);
  };
  const answer = (different: boolean) => {
    (closeModal ?? close)();
    done(different);
  };
  return (
    <ConfirmModal bAlertDialog strTitle={S.testTitle} strOKButtonText={T.cancel} onOK={leave} onCancel={leave} closeModal={() => undefined}>
      <div className="gl gl-scroll">
        <Styles />
        <div className="gl-note">{S.test}</div>
        <div style={{ display: "flex", justifyContent: "center", gap: 70, margin: "18px 0" }}>
          <Ring look="solid" c1="#ff0000" />
          <Ring look="solid" c1="#2050ff" />
        </div>
        <div className="gl-big" style={{ textAlign: "center" }}>{S.question}</div>
        <Focusable className="gl-buttons" flow-children="row">
          <Press onPress={() => answer(true)}>{S.yes}</Press>
          <Press onPress={() => answer(false)}>{S.no}</Press>
        </Focusable>
      </div>
    </ConfirmModal>
  );
}

export function openSideTest(act: Act, then?: () => Promise<unknown>) {
  const modal: { Close: () => void } = showModal(
    <SideTest close={() => modal.Close()} done={(different) => void act(async () => {
      const ok = await api.sideTest(different);
      if (different && then) await then();
      return ok;
    })} />, window, { strTitle: T.sides.testTitle });
}

/** Every game, or only the one that runs. */
export function ScopeChoice({ state, show, act }: { state: State; show: (game: boolean) => void; act: Act }) {
  const name = state.game.name || T.scope.nameless;
  if (state.game.appid == null) return null;
  const game = state.scope === "game";
  return (
    <>
      <Row>
        <Tabs list={[["all", T.scope.all], ["game", <span className="gl-clip">{name}</span>]]} now={state.scope} pick={(s) => show(s === "game")} />
        {game && <div className="gl-note">{state.own.lights ? T.scope.own(name) : T.scope.follows(name)}</div>}
      </Row>
      {game && state.own.lights && (
        <Row>
          <Item title={T.scope.like} press={() => void act(() => api.likeEveryGame("lights"))} />
        </Row>
      )}
    </>
  );
}

function Looks({ lights: l, state, act, set }: { lights: Lights; state: State; act: Act; set: Set }) {
  const S = T.sides;
  const { can } = state;
  const apart = l.color_right !== null && state.sides === true;
  const painted = (state.options[l.look as "breathe"]?.paint ?? "own") !== "own";
  const split = () => {
    const other = { color_right: l.color2 };
    if (state.sides === null) void act(async () => openSideTest(act, () => set(other)));
    else if (state.sides) void act(() => set(other));
  };
  return (
    <>
      <Row>
        <Focusable className={`gl-looks${can.looks.length === 4 ? " gl-two" : ""}`} flow-children="grid">
          {T.looks.filter(([id]) => can.looks.includes(id)).map(([id, name]) => (
            <Tap key={id} className={`gl-look${l.look === id ? " on" : ""}`} press={() => void act(() => set({ look: id }))}>
              <Ring look={id} c1={l.color} c2={l.color2} />
              {name}
            </Tap>
          ))}
        </Focusable>
        {!can.drawn && <div className="gl-note" style={{ paddingBottom: 4 }}>{T.main.calm}</div>}
      </Row>
      {ONE.includes(l.look) && (
        <>
          {painted && <Note>{T.options.painted}</Note>}
          {!painted && <ColorRow title={apart ? T.color.left : T.color.one} slot="color" value={l.color} act={act} set={set} />}
          {!painted && apart && <ColorRow title={T.color.right} slot="color_right" value={l.color_right!} act={act} set={set} />}
          {!painted && TWO.includes(l.look) && <ColorRow title={T.color.two} slot="color2" value={l.color2} act={act} set={set} />}
          {can.sides !== false && <Row>
            <div className="gl-metric-label">{S.title}</div>
            {state.sides === false ? (
              <div className="gl-note" style={{ padding: "4px 0 8px" }}>{S.cannot}</div>
            ) : (
              <Tabs list={[["same", S.same], ["different", S.different]]} now={apart ? "different" : "same"}
                pick={(id) => (id === "different" ? !apart && split() : void act(() => set({ color_right: null })))} />
            )}
          </Row>}
        </>
      )}
      {l.look !== "solid" && <Slide label={T.speed} value={l.speed} min={5} max={100} step={5} save={(v) => act(() => set({ speed: v }))} />}
      {hasOptions(l.look, can) && <MoreOptions item={l.look} state={state} act={act} set={set} />}
    </>
  );
}

function Reacts({ lights: l, state, act, set }: { lights: Lights; state: State; act: Act; set: Set }) {
  const M = T.music;
  const C = T.color;
  const { can } = state;
  const painted = (state.options[l.react as "music"]?.paint ?? "own") !== "own";
  const hears = l.react === "music" || l.react === "mic";
  return (
    <>
      <Row>
        <Focusable className="gl-looks" flow-children="grid">
          {T.reacts.filter(([id]) => can.reacts.includes(id)).map(([id, name]) => (
            <Tap key={id} className={`gl-look${l.react === id ? " on" : ""}`} press={() => void act(() => set({ react: id }))}>
              <span style={{ color: ACCENT, display: "inline-flex", fontSize: 20 }}>{ICONS[id]}</span>
              {name}
            </Tap>
          ))}
        </Focusable>
        <Demo lights={l} options={state.options} />
      </Row>
      {hears && (
        <>
          <Row>
            <div className="gl-metric-label" style={{ paddingTop: 8 }}>{M.title}</div>
            <Tabs list={M.list.filter(([id]) => id !== "spin" || can.looks.includes("spin")).map(([id, name]) => [id, name])} now={l.music_style} pick={(id) => void act(() => set({ music_style: id }))} />
            <div className="gl-note" style={{ paddingBottom: 6 }}>{M.list.find(([id]) => id === l.music_style)?.[2]}</div>
          </Row>
          {l.music_style === "pulse" && <PaintTabs item={l.react as "music" | "mic"} state={state} act={act} set={set} />}
          {l.music_style === "spin" && <Slide label={T.speed} value={l.speed} min={5} max={100} step={5} save={(v) => act(() => set({ speed: v }))} />}
          {l.music_style === "pulse" && !painted && (
            <>
              <ColorRow title={C.bass} slot="color" value={l.color} act={act} set={set} />
              <ColorRow title={C.high} slot="color2" value={l.color2} act={act} set={set} />
            </>
          )}
          <Slide label={M.sense} help={M.senseHelp} value={l.sense} min={0} max={100} step={5} save={(v) => act(() => set({ sense: v }))} />
          {l.react === "mic" && <Note>{M.headset}</Note>}
        </>
      )}
      {l.react === "vibration" && !painted && (
        <>
          <ColorRow title={C.calm} slot="color" value={l.color} act={act} set={set} />
          <ColorRow title={C.strong} slot="color2" value={l.color2} act={act} set={set} />
        </>
      )}
      {(l.react === "buttons" && !state.options.buttons.letters && !painted || l.react === "sticks" && state.options.sticks.style === "tilt") && <ColorRow title={C.one} slot="color" value={l.color} act={act} set={set} />}
      {l.react === "cover" && !state.has_cover && <Note>{T.noCover}</Note>}
      {hasOptions(l.react, can) && <MoreOptions item={l.react} state={state} act={act} set={set} />}
    </>
  );
}

export function LightChoice({ state, act, set }: { state: State; act: Act; set: Set }) {
  const l = state.lights;
  return (
    <>
      <Row>
        <div className="gl-metric-label" style={{ paddingTop: 6 }}>{T.main.title}</div>
        <Tabs list={T.main.list} now={l.mode ?? undefined} pick={(id) => void act(() => set({ mode: id }))} />
      </Row>
      {l.mode === "look" && <Looks lights={l} state={state} act={act} set={set} />}
      {l.mode === "react" && <Reacts lights={l} state={state} act={act} set={set} />}
      {(l.mode === "look" || l.mode === "react") && (
        <Slide label={T.brightness} value={l.brightness} min={5} max={100} step={5} save={(v) => act(() => set({ brightness: v }))} />
      )}
    </>
  );
}

export function Messages({ state, act }: { state: State; act: Act }) {
  const E = T.extras;
  return (
    <>
      <Note>{state.lights.mode === "look" || state.lights.mode === "react" ? E.about : E.needsLights}</Note>
      {E.list.filter(([id]) => state.can.extras.includes(id)).map(([id, label, help]) => (
        <Toggle key={id} label={label} help={help} on={!!state.extras[id]} set={(v) => void act(() => api.setExtra(id, v))} />
      ))}
    </>
  );
}
