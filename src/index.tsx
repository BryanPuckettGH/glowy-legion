import { Focusable, PanelSection, Router, staticClasses } from "@decky/ui";
import { addEventListener, definePlugin, removeEventListener, toaster } from "@decky/api";
import { useCallback, useEffect, useRef, useState } from "react";
import { FaBell, FaChevronRight, FaFilm, FaGamepad, FaHandPointer, FaLightbulb, FaSlidersH, FaWaveSquare } from "react-icons/fa";
import { version as BUILT } from "../package.json";
import { AppCard, openAbout, openWeb } from "./about";
import { Advanced } from "./advanced";
import { api, feels, vibrates, type Lights, type Scope, type State } from "./api";
import { BackButtons, PadSettings } from "./buttons";
import { CoffeeCard } from "./coffee";
import { sendCover } from "./covers";
import { Favorites, Star } from "./favorites";
import { openPick, openWelcome } from "./handheld";
import { FirstOne, Unknown } from "./help";
import { Hero } from "./hero";
import { KidBanner, openPin } from "./kid";
import { LightChoice, Messages, ScopeChoice } from "./lights";
import { GlowyLogo } from "./logo";
import { MovieList, movieName } from "./movies";
import { oneName, running, useSituation } from "./rename";
import { T } from "./strings";
import { ACCENT, Styles } from "./styles";
import { Note, Row, Section, Tap, type Act } from "./ui";
import { isOldPage, justUpdated, replaceOldPage, RestartPage, SafePage, useUpdate } from "./update";

const OLD_NAME = "Glowy Legion";
let greeting = false;       // the panel can be closed and opened again behind the welcome window

function Content() {
  const [state, setState] = useState<State | null>(null);
  const [wantGame, setWantGame] = useState<boolean | null>(null);
  // Every game first, unless the running one already has choices of its own.
  const scope: Scope = (wantGame ?? (state !== null && (state.own.lights || state.own.buttons))) ? "game" : "all";
  const shown = useRef(scope);
  shown.current = scope;
  const situation = useSituation();
  // Nothing else may be waiting for an answer, and one window is enough for the first time.
  const update = useUpdate(state !== null && situation === "one" && !state.welcome && !greeting && !state.kid.locked && !isOldPage(state.version));
  const refresh = useCallback(async () => {
    try {
      const s = await api.getState(shown.current);
      setState(s);
      return s;
    } catch (e) {
      console.error("Glowy Lights: no state", e);
      return null;
    }
  }, []);
  useEffect(() => {
    void refresh();
    const timer = setInterval(() => void refresh(), 3000);
    return () => clearInterval(timer);
  }, [refresh, scope]);

  const greet = state?.welcome && !state.kid.locked && !isOldPage(state.version);
  useEffect(() => {
    if (!greet || greeting) return;
    greeting = true;
    openWelcome(state, refresh);
  }, [greet]);

  if (situation !== "one") return <PanelSection><Note warn>{T.renamed[situation]}</Note></PanelSection>;
  if (!state) return <PanelSection><Note>{T.loading}</Note></PanelSection>;
  if (isOldPage(state.version)) return <PanelSection><RestartPage text={T.update.oldPage} /></PanelSection>;

  const { kid, can, device } = state;
  const again = () => void refresh();
  const act: Act = async (work) => {
    if (kid.locked) return openPin(kid, again);
    try {
      await work();
    } catch (e) {
      console.error("Glowy Lights: change failed", e);
    }
    await refresh();
  };
  const set = (change: Partial<Lights>) => {
    const { opts, ...now } = change;      // the second level is merged by the backend
    if (!opts) setState((s) => s && { ...s, lights: { ...s.lights, ...now } });     // at once, without waiting for the answer
    return api.setLight(change, state.scope);
  };
  const locked = kid.locked ? "gl-locked" : undefined;
  const count = Object.values(can.back).flat().filter((b) => state.buttons[b]).length;
  const messages = T.extras.list.filter(([id]) => state.extras[id] && can.extras.includes(id)).length;
  const vibration = vibrates(can);
  const about = () => openAbout(state);
  const visit = () => openWeb(T.credit.link);
  return (
    <div className="gl">
      <Styles />
      <PanelSection>
        <KidBanner kid={kid} refresh={again} />
        {update.available && !kid.locked && update.ui}
        {state.rivals.map((r) => (
          <Note key={r.name} warn>{T.rival(r.name, T.rivalWhat[r.controls] ?? r.controls)}</Note>
        ))}
        <Row>
          <Hero state={state} />
        </Row>
        {state.supported && device.fits ? <FirstOne state={state} /> : <Unknown picked={device.by_hand ? device.name : null} pick={() => void act(async () => openPick(state, again))} />}
        <div className={locked}>
          {(can.lights || can.remap) && <ScopeChoice state={state} show={setWantGame} act={act} />}
          {can.lights && <Favorites state={state} act={act} />}
          {/* The key: a slider that still has to save does so before the other choices are shown. */}
          {can.lights && <LightChoice key={`${state.scope}${state.game.appid}`} state={state} act={act} set={set} />}
          {!can.lights && (
            <>
              <Row><div className="gl-metric-label" style={{ paddingTop: 4 }}>{T.movies.title}</div></Row>
              <MovieList state={state} act={act} />
            </>
          )}
          {can.lights && state.lights.mode !== null && (
            <Row>
              <Focusable className="gl-links" flow-children="row">
                {state.lights.mode !== "dark" && <Star state={state} act={act} />}
                <Tap className="gl-link" press={() => void act(() => set({ mode: null }))}>
                  {T.main.leave}
                  <small>{device.family === "ally" ? T.main.leaveLater : T.main.leaveHelp(device.name ?? T.thisOne)}</small>
                </Tap>
              </Focusable>
            </Row>
          )}
          {can.lights && <Section id="messages" icon={<FaBell />} title={T.extras.title} hint={messages || undefined}>
            <Messages state={state} act={act} />
          </Section>}
          {state.buttons_here && can.remap && <Section id="buttons" icon={<FaGamepad />} title={T.buttons.title} hint={count || undefined}>
            {state.heir_out && state.heir === null && <Row><AppCard app="remappy" installed={null} text={T.heir.get} /></Row>}
            <BackButtons state={state} act={act} />
          </Section>}
          {state.buttons_here && feels(can) && <Section id="pad" icon={vibration ? <FaWaveSquare /> : <FaHandPointer />} title={T.pad.title(vibration, can.controls.includes("touchpad"))}>
            <PadSettings state={state} act={act} refresh={again} />
          </Section>}
          {!state.buttons_here && (state.heir !== null || state.heir_out) && (
            <Row>
              <div className="gl-sec">
                <AppCard app="remappy" installed={state.heir} text={state.moved && state.heir ? T.heir.moved : undefined} />
              </div>
            </Row>
          )}
          {can.lights && <Section id="movie" icon={<FaFilm />} title={T.movies.title} hint={state.movie === "steam" ? undefined : <span className="gl-clip">{movieName(state.movie)}</span>}>
            <MovieList state={state} act={act} />
          </Section>}
          <Section id="advanced" icon={<FaSlidersH />} title={T.advanced.title}>
            <Advanced state={state} act={act} refresh={refresh} />
          </Section>
        </div>
        {!update.available && update.ui}
        <Row>
          <AppCard app="steamy" installed={state.sister} />
          <Tap className="gl-item" press={about}>
            <GlowyLogo size={38} />
            <span className="grow">
              {T.about.title}
              <small>{T.about.version(state.version)}</small>
            </span>
            <FaChevronRight size={11} style={{ opacity: 0.6 }} />
          </Tap>
        </Row>
        <Row>
          <Tap className="gl-credit" press={visit}>
            {T.credit.by}
            <small>{T.credit.link}</small>
          </Tap>
        </Row>
        <Row>
          <CoffeeCard />
        </Row>
        {running === OLD_NAME && <Note>{T.renamed.listed}</Note>}
      </PanelSection>
    </div>
  );
}

function runningGame(): { appid: number | null; name: string | null } {
  try {
    const app = Router.MainRunningApp;
    return app ? { appid: Number(app.appid), name: app.display_name ?? null } : { appid: null, name: null };
  } catch {
    return { appid: null, name: null };
  }
}

export default definePlugin(() => {
  const icon = <FaLightbulb />;

  // Follow the running game while the menu is closed. Steam sometimes reports "no
  // game" for a few seconds, so a game counts as closed after 10 seconds without it.
  let last: number | null | undefined;
  let missing = 0;
  const gameTimer = setInterval(() => {
    const g = runningGame();
    if (g.appid == null && last != null && ++missing < 5) return;
    missing = 0;
    if (g.appid === last) return;
    api.setRunningGame(g.appid, g.name).then(
      (wantsCover) => {
        last = g.appid;
        if (wantsCover && g.appid != null) void sendCover(g.appid).catch((e) => console.warn("Glowy Lights: no cover", e));
      },
      (e) => console.error("Glowy Lights: game change failed", e),
    );
  }, 2000);

  const stopLooking = oneName(T.name, OLD_NAME);
  const updated = justUpdated();
  const stopReplacing = replaceOldPage((replaced) => {
    if (updated || replaced) toaster.toast({ title: T.name, body: T.update.done(BUILT), icon });
  });

  const low = addEventListener<[side: "left" | "right", pct: number]>("glowy_controller_low", (side, pct) => {
    toaster.toast({ title: T.name, body: T.controller.low(side, pct), icon });
  });

  const lost = addEventListener<[back: boolean]>("glowy_controllers_lost", (back) => {
    toaster.toast({ title: T.name, body: back ? T.reconnect.wasLost : T.reconnect.isLost, icon });
  });

  let hook: { unregister: () => void } | undefined;
  try {
    type Register = (cb: () => void) => { unregister: () => void };
    const sys = (window as unknown as { SteamClient?: { System?: Record<string, Register | undefined> } }).SteamClient?.System;
    hook = sys?.RegisterForOnResumeFromSuspend?.(() => void api.onResume());
  } catch (e) {
    console.warn("Glowy Lights: cannot tell when the device wakes up", e);
  }

  return {
    name: T.name,
    titleView: (
      <div className={staticClasses.Title} style={{ display: "flex", alignItems: "center", gap: 8 }}>
        <span style={{ color: ACCENT, display: "inline-flex" }}>{icon}</span>
        {T.name}
      </div>
    ),
    content: (
      <SafePage>
        <Content />
      </SafePage>
    ),
    icon,
    onDismount() {
      clearInterval(gameTimer);
      stopReplacing();
      stopLooking();
      removeEventListener("glowy_controller_low", low);
      removeEventListener("glowy_controllers_lost", lost);
      hook?.unregister();
    },
  };
});
