import { DropdownItem } from "@decky/ui";
import { useEffect, useState } from "react";
import { FaMicrophone, FaSave, FaUndo } from "react-icons/fa";
import { api, type State } from "./api";
import { openBackups } from "./backup";
import { HelpRow } from "./help";
import { openSideTest } from "./lights";
import { openMicTest } from "./mic";
import { T } from "./strings";
import { ACCENT } from "./styles";
import { Group, Item, Note, Row, Tabs, Toggle, type Act } from "./ui";

const A = T.advanced;

export function Advanced({ state, act, refresh }: { state: State; act: Act; refresh: () => void }) {
  const { can, extras, pad } = state;
  const sleeps = can.controls.includes("sleep_dark");
  useEffect(() => {
    if (sleeps) void api.readPad().then(refresh, () => undefined);
  }, [sleeps]);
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
  const mic = A.mics.find(([id]) => id === extras.mic);
  return (
    <>
      {can.lights && (
        <Group title={A.groups.battery}>
          <Toggle label={A.save} help={A.saveHelp} on={extras.save_battery} set={(v) => void act(() => api.setExtra("save_battery", v))} />
          {pad.sleep_dark !== undefined && (
            <Toggle label={A.sleepDark} help={A.sleepDarkHelp} on={pad.sleep_dark === "true"} set={(v) => void act(() => api.setPad("sleep_dark", String(v)))} />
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
        <Row>
          <Item opens icon={<FaSave size={14} color={ACCENT} />} title={T.backup.open} text={T.backup.openHelp} press={() => openBackups(state.kid.locked, refresh)} />
          <Item icon={<FaUndo size={13} color={ACCENT} />} title={sure ? A.putBackSure : A.putBack} text={A.putBackHelp(can.lights, can.remap || can.controls.length > 0)} press={back} />
        </Row>
        {note && <Note>{note}</Note>}
      </Group>
      <Group title={A.groups.help}>
        <HelpRow />
      </Group>
    </>
  );
}
