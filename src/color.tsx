import { ConfirmModal, Focusable, showModal } from "@decky/ui";
import { useEffect, useRef, useState, type CSSProperties, type PointerEvent } from "react";
import { FaChevronLeft, FaChevronRight, FaPlus } from "react-icons/fa";
import { api, type Lights } from "./api";
import { T } from "./strings";
import { Styles } from "./styles";
import { Press, Ring, Row, Tap, type Act } from "./ui";

const C = T.color;
export type Slot = "color" | "color2" | "color_right";
/** What the lights show while a color is looked at. */
type Trial = (color: string) => Partial<Lights>;
const QUICK = ["#ff2a3c", "#ff8a14", "#ffd21f", "#22d65a", "#1fc8e8", "#2f6bff", "#8b5cf6"];
const MANY = [...QUICK, "#ec4899", "#ff5a5a", "#ffb070", "#c8f03c", "#5af0b0", "#7ad8ff", "#7a9cff", "#c8a0ff", "#ffffff"];

function toHsv(hex: string): [number, number] {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
  const max = Math.max(r, g, b);
  const d = max - Math.min(r, g, b);
  if (!d) return [270, 0];
  const h = max === r ? ((g - b) / d + 6) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4;
  return [Math.round(h * 60) % 360, Math.round((100 * d) / max)];
}

/** Always as bright as it gets: how bright the lights are has its own slider. */
export function toHex(h: number, s: number): string {
  const f = (n: number) => {
    const k = (n + h / 60) % 6;
    return Math.round(255 * (1 - (s / 100) * Math.max(0, Math.min(k, 4 - k, 1))));
  };
  return `#${[f(5), f(3), f(1)].map((v) => v.toString(16).padStart(2, "0")).join("")}`;
}

function Track({ value, max, step, background, set }: { value: number; max: number; step: number; background: string; set: (v: number) => void }) {
  const box = useRef<HTMLDivElement>(null);
  const at = (e: PointerEvent) => {
    const r = box.current!.getBoundingClientRect();
    set(Math.round(Math.max(0, Math.min(1, (e.clientX - r.left) / r.width)) * max));
  };
  const down = (e: PointerEvent) => {
    e.currentTarget.setPointerCapture(e.pointerId);
    at(e);
  };
  const by = (d: number) => set(Math.max(0, Math.min(max, value + d)));
  return (
    <Focusable className="gl-buttons" flow-children="horizontal">
      <Press onPress={() => by(-step)}>
        <FaChevronLeft />
      </Press>
      <div ref={box} className="gl-track" style={{ background }} onPointerDown={down} onPointerMove={(e) => e.buttons && at(e)}>
        <i style={{ left: `${(100 * value) / max}%` }} />
      </div>
      <Press onPress={() => by(step)}>
        <FaChevronRight />
      </Press>
    </Focusable>
  );
}

function ColorModal({ trial, start, closeModal, close, use }: { trial: Trial; start: string; closeModal?: () => void; close: () => void; use: (c: string) => void }) {
  const [[h, s], setHs] = useState(() => toHsv(start));
  const color = toHex(h, s);
  // The sticks show it while choosing. It is repeated, because a try ends by itself.
  useEffect(() => {
    const show = () => void api.tryLight(trial(color)).catch(() => undefined);
    const soon = setTimeout(show, 60);
    const again = setInterval(show, 8000);
    return () => {
      clearTimeout(soon);
      clearInterval(again);
    };
  }, [color]);
  const leave = (keep: boolean) => {
    (closeModal ?? close)();
    if (keep) use(color);
    else void api.tryLight(null).catch(() => undefined);
  };
  return (
    <ConfirmModal strTitle={C.title} strOKButtonText={C.use} strCancelButtonText={T.cancel} onOK={() => leave(true)} onCancel={() => leave(false)} closeModal={() => undefined}>
      <div className="gl gl-scroll">
        <Styles />
        <div className="gl-note">{C.hint}</div>
        <div className="gl-picker">
          <Ring look="solid" c1={color} />
          <Focusable className="gl-colors" flow-children="grid">
            {MANY.map((c) => (
              <Tap key={c} className={`gl-swatch${c === color ? " on" : ""}`} style={{ background: c, "--c": c } as CSSProperties} press={() => setHs(toHsv(c))} />
            ))}
          </Focusable>
        </div>
        <div className="gl-metric-label">{C.hue}</div>
        <Track value={h} max={359} step={6} set={(v) => setHs([v, s || 100])} background="linear-gradient(90deg, #f00, #ff0, #0f0, #0ff, #00f, #f0f, #f00)" />
        <div className="gl-metric-label" style={{ display: "flex", justifyContent: "space-between" }}>
          <span>{C.soft}</span>
          <span>{C.strongTone}</span>
        </div>
        <Track value={s} max={100} step={5} set={(v) => setHs([h, v])} background={`linear-gradient(90deg, #fff, ${toHex(h, 100)})`} />
      </div>
    </ConfirmModal>
  );
}

export function openColor(start: string, trial: Trial, use: (color: string) => void) {
  const modal: { Close: () => void } = showModal(<ColorModal trial={trial} start={start} close={() => modal.Close()} use={use} />, window, { strTitle: C.title });
}

/** A row of colors, and the way to all the others. */
export function Swatches({ title, value, trial, use, open }: { title: string; value: string; trial: Trial; use: (color: string) => void; open?: () => void }) {
  const known = QUICK.includes(value);
  return (
    <Row>
      <div className="gl-metric-label">{title}</div>
      <Focusable className="gl-colors" flow-children="horizontal">
        {QUICK.map((c) => (
          <Tap key={c} className={`gl-swatch${c === value ? " on" : ""}`} style={{ background: c, "--c": c } as CSSProperties} press={() => use(c)} />
        ))}
        <Tap className={`gl-swatch more${known ? "" : " on"}`} style={{ background: known ? undefined : value, "--c": value } as CSSProperties} press={open ?? (() => openColor(value, trial, use))}>
          <span>
            <FaPlus />
          </span>
        </Tap>
      </Focusable>
    </Row>
  );
}

/** One of the colors in the panel. */
export function ColorRow({ title, slot, value, act, set }: { title: string; slot: Slot; value: string; act: Act; set: (change: Partial<Lights>) => Promise<unknown> }) {
  const trial = (c: string) => ({ [slot]: c });
  const use = (c: string) => void act(() => set({ [slot]: c }));
  return <Swatches title={title} value={value} trial={trial} use={use} open={() => void act(async () => openColor(value, trial, use))} />;
}
