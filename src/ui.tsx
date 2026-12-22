// Small shared pieces, most of them from Steamy Legion. Section is derived from Legion
// of Fans, Copyright (c) 2026 marcodifatta, BSD-3-Clause.
import { Focusable, PanelSectionRow, SliderField, ToggleField } from "@decky/ui";
import { useEffect, useRef, useState, type CSSProperties, type ReactNode } from "react";
import { FaCheck, FaChevronDown, FaChevronRight } from "react-icons/fa";
import { ACCENT } from "./styles";

/** Runs a change and shows the result. With Kid Mode locked it asks for the PIN instead. */
export type Act = (work: () => Promise<unknown>) => Promise<void>;

export const Row = ({ children }: { children: ReactNode }) => <PanelSectionRow>{children}</PanelSectionRow>;

export function Note({ children, warn }: { children: ReactNode; warn?: boolean }) {
  return (
    <Row>
      <div className="gl-note" style={{ padding: "4px 0", color: warn ? "#ffb86b" : undefined }}>
        {children}
      </div>
    </Row>
  );
}

/** Anything that can be pressed, with a finger or with A. */
export const Tap = ({ className, style, press, first, children }: { className: string; style?: CSSProperties; press: () => void; first?: boolean; children?: ReactNode }) => (
  <Focusable className={className} style={style} onActivate={press} onClick={press} preferredFocus={first}>
    {children}
  </Focusable>
);

export const Press = ({ on, first, onPress, children }: { on?: boolean; first?: boolean; onPress: () => void; children: ReactNode }) => (
  <Tap className={`gl-press${on ? " on" : ""}`} press={onPress} first={first}>
    {children}
  </Tap>
);

/** One of several choices in a pop-up. */
export function Card(props: { on: boolean; icon: ReactNode; title: string; text: string; pick: () => void }) {
  return (
    <Tap className={`gl-pick${props.on ? " on" : ""}`} press={props.pick}>
      <span className="gl-pick-icon">{props.icon}</span>
      <span className="gl-pick-text">
        {props.title}
        <small>{props.text}</small>
      </span>
      <span className="gl-pick-check">{props.on && <FaCheck size={12} />}</span>
    </Tap>
  );
}

/** A row in the panel: a choice, or something that opens. */
export function Item(props: { icon?: ReactNode; title: ReactNode; text?: ReactNode; on?: boolean; opens?: boolean; end?: ReactNode; press: () => void }) {
  return (
    <Tap className={`gl-item${props.on ? " on" : ""}`} press={props.press}>
      {props.icon}
      <span className="grow">
        {props.title}
        {props.text && <small>{props.text}</small>}
      </span>
      {props.end}
      {props.on && <FaCheck size={12} />}
      {props.opens && <FaChevronRight size={11} style={{ opacity: 0.6 }} />}
    </Tap>
  );
}

export function Tabs<Id extends string | null>({ list, now, pick }: { list: [Id, ReactNode][]; now: Id | undefined; pick: (id: Id) => void }) {
  return (
    <Focusable className={`gl-tabs${list.length === 2 ? " gl-two" : list.length === 4 ? " gl-four" : ""}`} flow-children="row">
      {list.map(([id, name]) => (
        <Tap key={String(id)} className={`gl-tab${now === id ? " on" : ""}`} press={() => pick(id)}>
          {name}
        </Tap>
      ))}
    </Focusable>
  );
}

const OPEN_KEY = "glowy-legion:open";
const openSections: Record<string, boolean> = (() => {
  try {
    return JSON.parse(localStorage.getItem(OPEN_KEY) ?? "{}");
  } catch {
    return {};
  }
})();

/** A titled part of a section. */
export const Group = ({ title, children }: { title: string; children: ReactNode }) => (
  <>
    <Row>
      <div className="gl-group">{title}</div>
    </Row>
    {children}
  </>
);

export function Section(props: { id: string; icon: ReactNode; title: string; hint?: ReactNode; children: ReactNode }) {
  const [open, setOpen] = useState(!!openSections[props.id]);
  const toggle = () => {
    openSections[props.id] = !open;
    try {
      localStorage.setItem(OPEN_KEY, JSON.stringify(openSections));
    } catch {
      /* only a convenience */
    }
    setOpen(!open);
  };
  return (
    <>
      <Row>
        <Tap className="gl-sec-head gl-sec" press={toggle}>
          <span className="gl-sec-title">
            <span style={{ color: ACCENT, display: "inline-flex" }}>{props.icon}</span>
            {props.title}
          </span>
          <span className="gl-sec-hint">
            {props.hint}
            {open ? <FaChevronDown size={11} /> : <FaChevronRight size={11} />}
          </span>
        </Tap>
      </Row>
      {open && <div className="gl-sec-body">{props.children}</div>}
    </>
  );
}

export const Toggle = (props: { label: ReactNode; help?: ReactNode; on: boolean; disabled?: boolean; set: (v: boolean) => void }) => (
  <Row>
    <ToggleField label={props.label} description={props.help} checked={props.on} disabled={props.disabled} onChange={props.set} />
  </Row>
);

/** Follows the thumb at once and saves when it rests, so polling cannot make it jump back. */
export function Slide(props: { label: ReactNode; help?: ReactNode; value: number; min: number; max: number; step: number; disabled?: boolean; save: (v: number) => Promise<unknown> }) {
  const [draft, setDraft] = useState<number | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const latest = useRef(props.save);
  latest.current = props.save;
  const unsaved = useRef<number | null>(null);
  const flush = async () => {
    const v = unsaved.current;
    unsaved.current = null;
    if (v !== null) await latest.current(v);
  };
  // Closing the menu right after moving a slider must not lose the change.
  useEffect(
    () => () => {
      if (timer.current) clearTimeout(timer.current);
      void flush();
    },
    [],
  );
  return (
    <Row>
      <SliderField
        label={props.label}
        description={props.help}
        value={draft ?? props.value}
        min={props.min}
        max={props.max}
        step={props.step}
        disabled={props.disabled}
        onChange={(v) => {
          setDraft(v);
          unsaved.current = v;
          if (timer.current) clearTimeout(timer.current);
          timer.current = setTimeout(async () => {
            await flush();
            if (unsaved.current === null) setDraft(null);
          }, 200);
        }}
      />
    </Row>
  );
}

/** A small stick ring that shows what a look does. */
export const Ring = ({ look, c1, c2 }: { look: string; c1: string; c2?: string }) => {
  const glow = { fire: "#ff7a1a", ocean: "#1a8cf0", aurora: "#1fd8a0", storm: "#4a5cd8", cycle: "#b06ae0", spin: "#b06ae0", party: "#e05ab8" }[look] ?? c1;
  return (
    <span className={`gl-ring ${look}`} style={{ "--c1": c1, "--c2": c2 ?? c1, "--glow": glow } as CSSProperties}>
      <i />
    </span>
  );
};
