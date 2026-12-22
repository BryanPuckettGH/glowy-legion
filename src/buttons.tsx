import { ConfirmModal, DropdownItem, Focusable, showModal } from "@decky/ui";
import { useEffect, useState, type ReactNode } from "react";
import { api, type Pad, type State } from "./api";
import { T } from "./strings";
import { Styles } from "./styles";
import { Item, Note, Press, Row, Tabs, Toggle, type Act } from "./ui";

const B = T.buttons;
const jobName = (job: string | undefined) => {
  if (!job) return B.normal;
  for (const [group, jobs] of B.jobs) {
    const name = jobs.find(([id]) => id === job)?.[1];
    if (name) return group.endsWith("stick") || group === "Arrows" ? `${group === "Arrows" ? "Arrow" : group}: ${name.toLowerCase()}` : name;
  }
  return job;
};

function JobModal({ button, now, closeModal, close, use }: { button: string; now?: string; closeModal?: () => void; close: () => void; use: (job: string | null) => void }) {
  const leave = closeModal ?? close;
  const pick = (job: string | null) => {
    leave();
    use(job);
  };
  return (
    <ConfirmModal bAlertDialog strTitle={B.pick(button)} strOKButtonText={T.cancel} onOK={leave} onCancel={leave} closeModal={() => undefined}>
      <div className="gl gl-scroll">
        <Styles />
        <Focusable className="gl-buttons">
          <Press on={!now} onPress={() => pick(null)}>{`${B.normal}: ${B.normalHelp.toLowerCase()}`}</Press>
        </Focusable>
        {B.jobs.map(([group, jobs]) => (
          <div key={group}>
            <div className="gl-metric-label">{group}</div>
            <Focusable className="gl-jobs" flow-children="grid">
              {jobs.map(([id, name]) => (
                <Press key={id} on={now === id} onPress={() => pick(id)}>
                  {name}
                </Press>
              ))}
            </Focusable>
          </div>
        ))}
      </div>
    </ConfirmModal>
  );
}

export function BackButtons({ state, act }: { state: State; act: Act }) {
  const game = state.scope === "game" ? state.game.name || "this game" : null;
  const open = (button: string) =>
    void act(async () => {
      const use = (job: string | null) => void act(async () => {
        await api.setButton(button, job, state.scope);     // a missing answer is shown below, not here
      });
      const modal: { Close: () => void } = showModal(
        <JobModal button={button} now={state.buttons[button]} close={() => modal.Close()} use={use} />, window, { strTitle: B.pick(button) });
    });
  return (
    <>
      <Note>
        {B.about} {game && B.own(game)}
      </Note>
      {!state.buttons_ok && <Note warn>{B.failed}</Note>}
      {B.groups.map(([title, buttons]) => (
        <Row key={title}>
          <div className="gl-metric-label" style={{ margin: "6px 0" }}>{title}</div>
          {buttons.map((b) => (
            <Item key={b} opens icon={<span className={`gl-key${state.buttons[b] ? " set" : ""}`}>{b}</span>} title={jobName(state.buttons[b])} press={() => open(b)} />
          ))}
        </Row>
      ))}
      {game && state.own.buttons && (
        <Row>
          <Item title={T.scope.like} press={() => void act(() => api.likeEveryGame("buttons"))} />
        </Row>
      )}
      <Note>{B.m1}</Note>
    </>
  );
}

/** Changes a setting of the controllers, and says so when they did not take it. */
export function usePad(act: Act): [set: (name: keyof Pad, value: string) => void, note: ReactNode] {
  const [failed, setFailed] = useState<keyof Pad | null>(null);
  const set = (name: keyof Pad, value: string) => void act(async () => setFailed((await api.setPad(name, value)) ? null : name));
  return [set, failed && <Note warn>{T.pad.failed} {T.pad.failedWhy[failed]}</Note>];
}

export function PadSettings({ state, act, refresh }: { state: State; act: Act; refresh: () => void }) {
  const P = T.pad;
  const { pad } = state;
  const strength = pad.strength;
  useEffect(() => {
    void api.readPad().then(refresh, () => undefined);      // only looks, so Kid Mode does not mind
  }, []);
  const [set, note] = usePad(act);
  const list = (name: "rumble" | "rumble_style", label: string, names: Record<string, string>) =>
    pad[name] !== undefined && (
      <Row>
        <DropdownItem label={label} rgOptions={Object.entries(names).map(([data, text]) => ({ data, label: text }))} selectedOption={pad[name]} onChange={(o) => set(name, o.data)} />
      </Row>
    );
  const flip = (name: "touchpad" | "touchpad_rumble", label: string) =>
    pad[name] !== undefined && <Toggle label={label} on={pad[name] === "true"} set={(v) => set(name, String(v))} />;
  if (!Object.keys(pad).length) return <Note>{P.missing}</Note>;
  return (
    <>
      {note}
      {strength !== undefined && (
        <Row>
          <div className="gl-metric-label" style={{ paddingTop: 6 }}>{P.rumble}</div>
          <Tabs list={Object.entries(P.strengths)} now={strength} pick={(v) => set("strength", v)} />
          <div className="gl-note" style={{ paddingBottom: 6 }}>{strength === "other" && `${P.other}. `}{P.strengthHelp}</div>
        </Row>
      )}
      {list("rumble", P.rumble, P.rumbles)}
      {pad.rumble !== "off" && list("rumble_style", P.style, P.styles)}
      {flip("touchpad", P.touchpad)}
      {pad.touchpad === "true" && flip("touchpad_rumble", P.touchpadRumble)}
    </>
  );
}
