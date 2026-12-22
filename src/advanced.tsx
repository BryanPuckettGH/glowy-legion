import { DropdownItem } from "@decky/ui";
import { useEffect, useState } from "react";
import { FaHandSparkles, FaMicrophone, FaSave, FaUndo } from "react-icons/fa";
import { api, vibrates, type State } from "./api";
import { openBackups } from "./backup";
import { usePad } from "./buttons";
import { OwnGames } from "./games";
import { HandheldGroup, openWelcome, type Refresh } from "./handheld";
import { HelpRow } from "./help";
import { openSideTest } from "./lights";
import { openMicTest } from "./mic";
import { ReconnectRow } from "./reconnect";
import { T } from "./strings";
import { ACCENT } from "./styles";
import { Group, Item, Note, Row, Tabs, Toggle, type Act } from "./ui";

const A = T.advanced;

export function Advanced({ state, act, refresh }: { state: State; act: Act; refresh: Refresh }) {
  const { can, extras, pad } = state;
  const reads = can.controls.includes("sleep_dark") || can.controls.includes("auto_off");
  useEffect(() => {
    if (reads) void api.readPad().then(refresh, () => undefined);
  }, [reads]);
  const [sure, setSure] = useState(false);
  const [note, setNote] = useState<string | null>(null);
  const [setPad, padNote] = usePad(act);
  const back = () => {
    if (!sure) return setSure(true);
    setSure(false);
    void act(async () => {
      const ok = await api.putBack();
      setNote(ok ? A.putBackDone : T.backup.failed);
      return ok;
    });
  };
  const mic = A.mics.find(([id]) => id === extras.mic);
  const { parts } = A;
  const touches = [can.lights && parts.lights, can.remap && parts.buttons, vibrates(can) && parts.vibration, can.controls.includes("touchpad") && parts.touchpad, parts.movie, parts.mic].filter(Boolean).join(A.comma);
  const touched = touches[0].toUpperCase() + touches.slice(1);
  return (
    <>
      {can.lights && (
        <Group title={A.groups.battery}>
          <Toggle label={A.save} help={A.saveHelp} on={extras.save_battery} set={(v) => void act(() => api.setExtra("save_battery", v))} />
          {pad.sleep_dark !== undefined && (
            <Toggle label={A.sleepDark} help={A.sleepDarkHelp} on={pad.sleep_dark === "true"} set={(v) => setPad("sleep_dark", String(v))} />
          )}
          {can.extras.includes("idle_min") && (
            <Row>
              <DropdownItem
                label={A.idle}
                layout="below"
                rgOptions={Object.entries(A.idleOptions).map(([k, label]) => ({ data: Number(k), label }))}
                selectedOption={extras.idle_min}
                onChange={(o) => void act(() => api.setExtra("idle_min", o.data))}
              />
            </Row>
          )}
          {pad.auto_off !== undefined && (
            <Row>
              <DropdownItem
                label={A.autoOff}
                description={A.autoOffHelp}
                layout="below"
                rgOptions={[...(pad.auto_off === "other" ? [["other", T.pad.other]] : []), ...A.autoOffOptions].map(([data, label]) => ({ data, label }))}
                selectedOption={pad.auto_off}
                onChange={(o) => o.data !== "other" && setPad("auto_off", o.data)}
              />
            </Row>
          )}
          {padNote}
        </Group>
      )}
      {can.sides === null && (
        <Group title={A.groups.sides}>
          <Row>
            <Item opens title={A.test} text={state.sides === null ? A.sides.unknown : state.sides ? A.sides.yes : A.sides.no} press={() => void act(async () => openSideTest(act))} />
          </Row>
        </Group>
      )}
      <Group title={A.groups.mic}>
        <Row>
          <Tabs list={A.mics.map(([id, name]) => [id, name])} now={extras.mic} pick={(id) => void act(() => api.setExtra("mic", id))} />
          <div className="gl-note" style={{ paddingBottom: 8 }}>{A.micState[`${extras.mic}.${state.headset.state}`] ?? A.micState[state.headset.state] ?? mic?.[2]}</div>
          <Item opens icon={<FaMicrophone size={14} color={ACCENT} />} title={A.mic} text={A.micHelp} press={() => void act(async () => openMicTest())} />
        </Row>
      </Group>
      <Group title={A.groups.yours}>
        <OwnGames games={state.games} act={act} />
        <Row>
          <Item opens icon={<FaSave size={14} color={ACCENT} />} title={T.backup.open} text={T.backup.openHelp} press={() => openBackups(state.kid.locked, () => void refresh())} />
          <Item icon={<FaUndo size={13} color={ACCENT} />} title={sure ? A.putBackSure : A.putBack} text={A.putBackHelp(touched)} press={back} />
        </Row>
        {note && <Note>{note}</Note>}
      </Group>
      <HandheldGroup state={state} act={act} refresh={refresh} />
      <Group title={A.groups.help}>
        {state.reconnect && <ReconnectRow state={state} act={act} />}
        <HelpRow />
        <Row>
          <Item opens icon={<FaHandSparkles size={14} color={ACCENT} />} title={T.welcome.again} press={() => void act(async () => openWelcome({ ...state, asked: false }, refresh))} />
        </Row>
      </Group>
    </>
  );
}
