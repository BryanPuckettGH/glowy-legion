// The second level: a window with everything that can be adjusted for one look or reaction.
import { ConfirmModal, Focusable, showModal } from "@decky/ui";
import { useState } from "react";
import { FaMinus, FaPlus, FaSlidersH, FaTrash } from "react-icons/fa";
import type { Can, Lights, Options, State } from "./api";
import { openColor, Swatches } from "./color";
import { hour } from "./demo";
import { T } from "./strings";
import { ACCENT, Styles } from "./styles";
import { Item, Press, Row, Slide, Tabs, Toggle, type Act } from "./ui";

const O = T.options;
const MOST = 8;      // steps, the same as in options.py
type Values = Record<string, unknown>;
type Step = [number, string];
type Field =
  | { key: string; kind: "pick" | "range" | "switch" | "color"; when?: (v: Values, l: Lights) => boolean; min?: number; max?: number; step?: number; unit?: string }
  | { key: string; kind: "steps"; when?: undefined };

const moving = (v: Values) => v.paint === "flow";
const pulse = (_: Values, l: Lights) => l.music_style === "pulse";
const meter = (_: Values, l: Lights) => l.music_style === "meter";
const paint: Field[] = [{ key: "paint", kind: "pick" }, { key: "pace", kind: "range", when: moving }];
const low: Field = { key: "low", kind: "range", min: 0, max: 60, step: 2 };
const fade: Field = { key: "fade", kind: "pick" };
const sound: Field[] = [
  { key: "pace", kind: "range", when: (v, l) => pulse(v, l) && moving(v) },
  { key: "calm", kind: "color", when: meter }, { key: "middle", kind: "color", when: meter }, { key: "loud", kind: "color", when: meter },
  fade, low,
];
const mine: Field[] = [{ key: "mine", kind: "switch" }];
const steps: Field[] = [{ key: "steps", kind: "steps" }, { key: "blend", kind: "switch" }];
const FIELDS: Record<string, Field[]> = {
  breathe: [...paint, low], heartbeat: [...paint, low], stars: [...paint, low],
  fire: mine, ocean: mine, aurora: mine, storm: mine, party: mine,
  music: sound, mic: sound,
  vibration: [...paint, fade, low],
  buttons: [
    { key: "letters", kind: "switch" }, { key: "paint", kind: "pick", when: (v) => !v.letters }, { key: "pace", kind: "range", when: (v) => !v.letters && moving(v) },
    fade, low,
  ],
  sticks: [{ key: "style", kind: "pick" }, low],
  cover: [{ key: "pace", kind: "range" }],
  battery: [
    { key: "show", kind: "pick" }, { key: "charge", kind: "pick" }, { key: "pace", kind: "range", when: (v) => v.charge !== "steady" },
    { key: "full", kind: "color" }, { key: "half", kind: "color" }, { key: "half_at", kind: "range", min: 30, max: 80, step: 5, unit: "%" },
    { key: "empty", kind: "color" }, { key: "empty_at", kind: "range", min: 5, max: 25, step: 5, unit: "%" },
  ],
  temperature: steps, daytime: steps,
};
/** What needs a light that is drawn many times a second. */
const DRAWN = ["breathe", "cover", "battery.count", "battery.fill", "blend"];
const fields = (item: string, can: Can) => (DRAWN.includes(item) && !can.drawn ? [] : (FIELDS[item] ?? [])).filter((f) => can.drawn || !DRAWN.includes(f.key));
export const hasOptions = (item: string, can: Can) => fields(item, can).length > 0;

/** The sticks show a color while it is being chosen. */
const plain = (color: string): Partial<Lights> => ({ mode: "look", look: "solid", color, color_right: null });

function Steps({ item, list, set }: { item: string; list: Step[]; set: (v: Step[]) => void }) {
  const [least, most] = item === "temperature" ? [20, 105] : [0, 23];
  const name = (v: number) => (item === "temperature" ? `${v}°C` : hour(v));
  const change = (i: number, s: Step) => set(list.map((old, n) => (n === i ? s : old)));
  const move = (i: number, by: number) => {
    const v = list[i][0] + by;
    if (v > (i ? list[i - 1][0] : least - 1) && v < (i < list.length - 1 ? list[i + 1][0] : most + 1)) change(i, [v, list[i][1]]);
  };
  // A new step goes where there is the most room.
  const gaps = [...list.slice(1).map((s, i) => s[0] - list[i][0]), Math.floor((most - list[list.length - 1][0]) / 2)];
  const at = gaps.indexOf(Math.max(...gaps));
  const add = () => {
    const from = list[at];
    set([...list.slice(0, at + 1), [from[0] + Math.floor(gaps[at] / 2), from[1]], ...list.slice(at + 1)]);
  };
  return (
    <div className="gl-steps">
      <div className="gl-note">{O.stepsHelp[item]}</div>
      {list.map(([v, color], i) => (
        <Focusable key={i} className="gl-step" flow-children="row">
          <Press onPress={() => openColor(color, plain, (c) => change(i, [v, c]))}>
            <i style={{ background: color }} />
            {O.color}
          </Press>
          <span>{O.from}</span>
          <Press onPress={() => move(i, -1)}><FaMinus size={11} /></Press>
          <b>{name(v)}</b>
          <Press onPress={() => move(i, 1)}><FaPlus size={11} /></Press>
          {list.length > 2 && <Press onPress={() => set(list.filter((_, n) => n !== i))}><FaTrash size={12} /></Press>}
        </Focusable>
      ))}
      {list.length < MOST && gaps[at] > 1 && (
        <Focusable className="gl-buttons"><Press onPress={add}>{O.add}</Press></Focusable>
      )}
    </div>
  );
}

type Set = (change: Partial<Lights>) => Promise<unknown>;

function OptionsModal({ item, start, options, can, set, closeModal, close }: { item: string; start: Lights; options: Options; can: Can; set: Set; closeModal?: () => void; close: () => void }) {
  const [v, setV] = useState<Values>((options as unknown as Record<string, Values>)[item]);
  const [colors, setColors] = useState({ color: start.color, color2: start.color2 });
  const [touched, setTouched] = useState(false);
  const save = async (key: string, value: unknown) => {
    setV((old) => ({ ...old, [key]: value }));
    setTouched(true);
    await set({ opts: { [item]: { [key]: value } } } as Partial<Lights>);
  };
  const leave = closeModal ?? close;
  const reset = () => {
    void set({ opts: { [item]: null } } as unknown as Partial<Lights>);
    leave();
  };
  const own = (slot: "color" | "color2") => (
    <Swatches
      key={slot} title={T.color[slot === "color" ? "one" : "two"]} value={colors[slot]} trial={(c) => ({ [slot]: c })}
      use={(c) => {
        setColors((old) => ({ ...old, [slot]: c }));
        void set({ [slot]: c });
      }}
    />
  );
  const show = (f: Field) => {
    if (f.when && !f.when(v, start)) return null;
    const label = O.labels[`${item}.${f.key}`] ?? O.labels[f.key];
    const help = O.help[`${item}.${f.key}`] ?? O.help[f.key];
    const value = v[f.key];
    if (f.kind === "steps") return <Steps key={f.key} item={item} list={value as Step[]} set={(list) => void save(f.key, list)} />;
    if (f.kind === "color") return <Swatches key={f.key} title={label} value={value as string} trial={plain} use={(c) => void save(f.key, c)} />;
    if (f.kind === "switch") return <Toggle key={f.key} label={label} help={help} on={value as boolean} set={(on) => void save(f.key, on)} />;
    if (f.kind === "range")
      return <Slide key={f.key} label={f.unit ? `${label}: ${String(value)}${f.unit}` : label} help={help} value={value as number} min={f.min ?? 5} max={f.max ?? 100} step={f.step ?? 5} save={(n) => save(f.key, n)} />;
    const list = (O.picks[f.key] ?? []).filter(([id]) => !(f.key === "paint" && item === "stars" && id === "beat") && (can.drawn || !DRAWN.includes(`${item}.${id}`)));
    return (
      <Row key={f.key}>
        <div className="gl-metric-label" style={{ paddingTop: 8 }}>{label}</div>
        <Tabs list={list.map(([id, name]) => [id, name])} now={value as string} pick={(id) => void save(f.key, id)} />
        <div className="gl-note" style={{ paddingBottom: 6 }}>{O.about[`${item}.${String(value)}`] ?? list.find(([id]) => id === value)?.[2]}</div>
      </Row>
    );
  };
  return (
    <ConfirmModal strTitle={O.title(name(item))} strOKButtonText={T.done} bAlertDialog onOK={leave} onCancel={leave} closeModal={() => undefined}>
      <div className="gl gl-scroll">
        <Styles />
        <div className="gl-note" style={{ paddingBottom: 6 }}>{O.hint}</div>
        {fields(item, can).map(show)}
        {v.mine === true && (<>{own("color")}{own("color2")}</>)}
        {(touched || item in start.opts) && (
          <Focusable className="gl-buttons"><Press onPress={reset}>{O.reset}</Press></Focusable>
        )}
      </div>
    </ConfirmModal>
  );
}

const name = (item: string) => T.looks.find(([id]) => id === item)?.[1] ?? T.reacts.find(([id]) => id === item)?.[1] ?? item;

/** Own colors, rainbow or surprise. With sound this is wanted often, so it is in the panel. */
export function PaintTabs({ item, state, act, set }: { item: "music" | "mic"; state: State; act: Act; set: Set }) {
  const now = state.options[item].paint;
  return (
    <Row>
      <div className="gl-metric-label" style={{ paddingTop: 8 }}>{O.labels.paint}</div>
      <Tabs list={O.picks.paint.map(([id, label]) => [id, label])} now={now as string} pick={(id) => void act(() => set({ opts: { [item]: { paint: id } } }))} />
      {now !== "own" && <div className="gl-note" style={{ paddingBottom: 6 }}>{O.about[`${item}.${now}`] ?? O.picks.paint.find(([id]) => id === now)?.[2]}</div>}
    </Row>
  );
}

/** The row that opens it. */
export function MoreOptions({ item, state, act, set }: { item: string; state: State; act: Act; set: Set }) {
  const open = () =>
    void act(async () => {
      const modal: { Close: () => void } = showModal(
        <OptionsModal item={item} start={state.lights} options={state.options} can={state.can} set={(c) => act(() => set(c))} close={() => modal.Close()} />, window, { strTitle: O.title(name(item)) });
    });
  return (
    <Row>
      <Item opens icon={<FaSlidersH size={14} color={ACCENT} />} title={O.title(name(item))} text={O.what[item] ?? O.what[item in FIELDS && FIELDS[item] === mine ? "mine" : "paint"]} press={open} />
    </Row>
  );
}
