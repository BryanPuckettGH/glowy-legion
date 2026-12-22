// A small example of what a reaction does, played over and over. It uses the colors that
// were really chosen, so changing one shows here as well.
import { useEffect, useState } from "react";
import type { Lights, Options } from "./api";
import { toHex } from "./color";
import { T } from "./strings";
import { Ring } from "./ui";

const D = T.demo;
const STEP_MS = 1300;
const OFF = "#26262c";
type Scene = [what: string, color: string];

export const hour = (h: number) => `${h % 12 || 12} ${h < 12 ? "AM" : "PM"}`;

function scenes(react: string, l: Lights, all: Options): Scene[] {
  const own = (o: { paint: string }, colors: string[]) =>
    o.paint === "own" ? colors : colors.map((_, i) => toHex((i * 137 + 280) % 360, 100));
  if (react === "music" || react === "mic") {
    const o = all[react];
    const words = react === "music" ? D.music : D.mic;
    const c = l.music_style === "pulse" ? own(o, [l.color, l.color2]) : l.music_style === "meter" ? [o.middle, o.loud] : l.music_style === "spin" ? ["spin", "spin"] : ["#3ce06a", "#ff3b4e"];
    return [[words[0], OFF], [words[1], c[0]], [words[0], OFF], [words[2], c[1]]];
  }
  if (react === "vibration") {
    const c = own(all.vibration, [l.color, l.color2]);
    return [[D.vibration[0], OFF], [D.vibration[1], c[0]], [D.vibration[0], OFF], [D.vibration[2], c[1]]];
  }
  if (react === "buttons") {
    const c = all.buttons.letters ? ["#1aff33", "#ff0d0d", "#0d59ff", "#ffbf00"] : own(all.buttons, [l.color, l.color, l.color, l.color]);
    return ["A", "B", "X", "Y"].flatMap((b, i): Scene[] => [[D.press(b), c[i]], [D.release, OFF]]);
  }
  if (react === "sticks") {
    if (all.sticks.style === "tilt") return [[D.sticks[4], OFF], [D.sticks[5], l.color]];
    return D.sticks.slice(0, 4).map((w, i) => [w, toHex(i * 90, 100)]);
  }
  if (react === "cover") return D.cover;
  if (react === "battery") {
    const o = all.battery;
    return [["100%", o.full], [`${o.half_at}%`, o.half], [`${o.empty_at}%`, o.empty]];
  }
  if (react === "temperature") return all.temperature.steps.map(([t, c], i) => [i ? D.from(`${t}°C`) : D.below(`${all.temperature.steps[1][0]}°C`), c]);
  return all.daytime.steps.map(([h, c]) => [hour(h), c]);
}

export function Demo({ lights, options }: { lights: Lights; options: Options }) {
  const [n, setN] = useState(0);
  useEffect(() => {
    setN(0);
    const timer = setInterval(() => setN((i) => i + 1), STEP_MS);
    return () => clearInterval(timer);
  }, [lights.react]);
  const list = scenes(lights.react, lights, options);
  const [what, color] = list[n % list.length];
  const info = T.reacts.find(([id]) => id === lights.react);
  return (
    <div className="gl-demo">
      <div>
        <Ring look={color === "spin" ? "spin" : "solid"} c1={color === "spin" ? "#c58af0" : color} />
        <b>{what}</b>
      </div>
      <span>{info?.[2]}</span>
    </div>
  );
}
