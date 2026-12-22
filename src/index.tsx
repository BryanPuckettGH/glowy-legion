import { ButtonItem, DropdownItem, PanelSection, Router, staticClasses } from "@decky/ui";
import { definePlugin, toaster } from "@decky/api";
import { useCallback, useEffect, useRef, useState } from "react";
import { FaBell, FaChevronRight, FaFilm, FaGamepad, FaLightbulb, FaSlidersH, FaWaveSquare } from "react-icons/fa";
import { version as BUILT } from "../package.json";
import { openAbout, openWeb, SisterCard } from "./about";
import { api, type Lights, type Scope, type State } from "./api";
import { openBackups } from "./backup";
import { BackButtons, PadSettings } from "./buttons";
import { CoffeeCard } from "./coffee";
import { sendCover } from "./covers";
import { Hero } from "./hero";
import { KidBanner, openPin } from "./kid";
import { LightChoice, Messages, openSideTest, ScopeChoice } from "./lights";
import { GlowyLogo } from "./logo";
import { openMicTest } from "./mic";
import { MovieList, movieName } from "./movies";
import { T } from "./strings";
import { ACCENT, Styles } from "./styles";
import { Group, Note, Row, Section, Tap, Toggle, type Act } from "./ui";
import { isOldPage, justUpdated, replaceOldPage, RestartPage, SafePage, useUpdate } from "./update";

function Advanced({ state, act, refresh }: { state: State; act: Act; refresh: () => void }) {
  const A = T.advanced;
  const [sure, setSure] = useState(false);
  const [note, setNote] = useState<string | null>(null);
  const back = () => {
    if (!sure) return setSure(true);
    setSure(false);
    void act(async () => {
      const ok = await api.putBack();
      setNote(ok ? A.putBackDone : T.backup.failed);
      return ok;
    });
  };
  const report = async () => {
    const path = await api.saveReport().catch(() => null);
    setNote(path ? A.reportDone(path) : A.reportFailed);
  };
  return (
    <>
      <Group title={A.groups.battery}>
        <Toggle label={A.save} help={A.saveHelp} on={state.extras.save_battery} set={(v) => void act(() => api.setExtra("save_battery", v))} />
        <Row>
          <DropdownItem
            label={A.idle}
            layout="below"
            rgOptions={Object.entries(A.idleOptions).map(([k, label]) => ({ data: Number(k), label }))}
            selectedOption={state.extras.idle_min}
            onChange={(o) => void act(() => api.setExtra("idle_min", o.data))}
          />
        </Row>
      </Group>
      <Group title={A.groups.sides}>
        <Row>
          <ButtonItem layout="below" description={state.sides === null ? A.sides.unknown : state.sides ? A.sides.yes : A.sides.no} onClick={() => void act(async () => openSideTest(act))}>
            {A.test}
          </ButtonItem>
        </Row>
      </Group>
      <Group title={A.groups.headset}>
        <Toggle
          label={A.headset}
          help={(state.extras.headset_mic && A.headsetState[state.headset.state]) || A.headsetHelp}
          on={state.extras.headset_mic}
          set={(v) => void act(() => api.setExtra("headset_mic", v))}
        />
        <Row>
          <ButtonItem layout="below" description={A.micHelp} onClick={() => void act(async () => openMicTest())}>
            {A.mic}
          </ButtonItem>
        </Row>
      </Group>
      <Group title={A.groups.yours}>
        <Row>
          <ButtonItem layout="below" description={T.backup.openHelp} onClick={() => openBackups(state.kid.locked, refresh)}>
            {T.backup.open}
          </ButtonItem>
        </Row>
        <Row>
          <ButtonItem layout="below" description={A.putBackHelp} onClick={back}>
            {sure ? A.putBackSure : A.putBack}
          </ButtonItem>
        </Row>
      </Group>
      <Group title={A.groups.help}>
        <Row>
          <ButtonItem layout="below" description={A.reportHelp} onClick={() => void report()}>
            {A.report}
          </ButtonItem>
        </Row>
      </Group>
      {note && <Note>{note}</Note>}
    </>
  );
}

function Content() {
  const [state, setState] = useState<State | null>(null);
  const [wantGame, setWantGame] = useState<boolean | null>(null);
  // Every game first, unless the running one already has choices of its own.
  const scope: Scope = (wantGame ?? (state !== null && (state.own.lights || state.own.buttons))) ? "game" : "all";
  const shown = useRef(scope);
  shown.current = scope;
  const update = useUpdate();
  const refresh = useCallback(async () => {
    try {
      const s = await api.getState(shown.current);
      setState(s);
    } catch (e) {
      console.error("Glowy Legion: no state", e);
    }
  }, []);
  useEffect(() => {
    void refresh();
    const timer = setInterval(() => void refresh(), 3000);
    return () => clearInterval(timer);
  }, [refresh, scope]);

  if (!state) return <PanelSection><Note>{T.loading}</Note></PanelSection>;
  if (isOldPage(state.version)) return <PanelSection><RestartPage text={T.update.oldPage} /></PanelSection>;

  const { kid } = state;
  const again = () => void refresh();
  const act: Act = async (work) => {
    if (kid.locked) return openPin(kid, again);
    try {
      await work();
    } catch (e) {
      console.error("Glowy Legion: change failed", e);
    }
    await refresh();
  };
  const set = (change: Partial<Lights>) => {
    const { opts, ...now } = change;      // the second level is merged by the backend
    if (!opts) setState((s) => s && { ...s, lights: { ...s.lights, ...now } });     // at once, without waiting for the answer
    return api.setLight(change, state.scope);
  };
  const locked = kid.locked ? "gl-locked" : undefined;
  const count = Object.keys(state.buttons).length;
  const messages = T.extras.list.filter(([id]) => state.extras[id]).length;
  const about = () => openAbout(state.version, state.sister);
  const visit = () => openWeb(T.credit.link);
  return (
    <div className="gl">
      <Styles />
      <PanelSection>
        <KidBanner kid={kid} refresh={again} />
        {update.available && !kid.locked && update.ui}
        {!state.supported ? (
          <Note warn>{T.notSupported(state.model)}</Note>
        ) : (
          <>
            {state.rivals.map((r) => (
              <Note key={r.name} warn>{T.rival(r.name, r.controls)}</Note>
            ))}
            <Row>
              <Hero state={state} />
            </Row>
            <div className={locked}>
              <ScopeChoice state={state} show={setWantGame} act={act} />
              {/* The key: a slider that still has to save does so before the other choices are shown. */}
              <LightChoice key={`${state.scope}${state.game.appid}`} state={state} act={act} set={set} />
              {state.lights.mode !== null && (
                <Row>
                  <Tap className="gl-link" press={() => void act(() => set({ mode: null }))}>
                    {T.main.leave}
                    <small>{T.main.leaveHelp}</small>
                  </Tap>
                </Row>
              )}
              <Section id="messages" icon={<FaBell />} title={T.extras.title} hint={messages || undefined}>
                <Messages state={state} act={act} />
              </Section>
              <Section id="buttons" icon={<FaGamepad />} title={T.buttons.title} hint={count || undefined}>
                <BackButtons state={state} act={act} />
              </Section>
              <Section id="pad" icon={<FaWaveSquare />} title={T.pad.title}>
                <PadSettings state={state} act={act} refresh={again} />
              </Section>
              <Section id="movie" icon={<FaFilm />} title={T.movies.title} hint={state.movie === "steam" ? undefined : <span className="gl-clip">{movieName(state.movie)}</span>}>
                <MovieList state={state} act={act} />
              </Section>
              <Section id="advanced" icon={<FaSlidersH />} title={T.advanced.title}>
                <Advanced state={state} act={act} refresh={again} />
              </Section>
            </div>
          </>
        )}
        {!update.available && update.ui}
        <Row>
          <SisterCard installed={state.sister} />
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
        if (wantsCover && g.appid != null) void sendCover(g.appid).catch((e) => console.warn("Glowy Legion: no cover", e));
      },
      (e) => console.error("Glowy Legion: game change failed", e),
    );
  }, 2000);

  const updated = justUpdated();
  const stopReplacing = replaceOldPage((replaced) => {
    if (updated || replaced) toaster.toast({ title: T.name, body: T.update.done(BUILT), icon });
  });

  let hook: { unregister: () => void } | undefined;
  try {
    type Register = (cb: () => void) => { unregister: () => void };
    const sys = (window as unknown as { SteamClient?: { System?: Record<string, Register | undefined> } }).SteamClient?.System;
    hook = sys?.RegisterForOnResumeFromSuspend?.(() => void api.onResume());
  } catch (e) {
    console.warn("Glowy Legion: cannot tell when the device wakes up", e);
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
      hook?.unregister();
    },
  };
});
