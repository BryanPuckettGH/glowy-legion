import { callable } from "@decky/api";
import type { Maker } from "./pickwindow";
import type { Found } from "./updatewindow";

export type Scope = "all" | "game";
export type Mode = "look" | "react" | "dark" | null;
export type Lights = {
  mode: Mode;
  look: string;
  react: string;
  color: string;
  color2: string;
  color_right: string | null;
  speed: number;
  brightness: number;
  music_style: string;
  sense: number;
  /** The second level: only what was changed. `State.options` has all of them. */
  opts: Partial<Record<keyof Options, Record<string, unknown> | null>>;
};
type Paint = { paint: "own" | "flow" | "beat"; pace: number };
type Low = { low: number };
type Fade = { fade: "short" | "normal" | "long" };
type Mine = { mine: boolean };
type Steps = { steps: [number, string][]; blend: boolean };
type Sound = Paint & Low & Fade & { calm: string; middle: string; loud: string };
export type Options = {
  breathe: Paint & Low; heartbeat: Paint & Low; stars: Paint & Low;
  fire: Mine; ocean: Mine; aurora: Mine; storm: Mine; party: Mine;
  music: Sound; mic: Sound;
  vibration: Paint & Low & Fade;
  buttons: Paint & Low & Fade & { letters: boolean };
  sticks: Low & { style: "wheel" | "tilt" };
  cover: { pace: number };
  battery: {
    show: "color" | "dim" | "count"; charge: "pulse" | "fill" | "steady"; pace: number;
    full: string; half: string; empty: string; half_at: number; empty_at: number;
  };
  temperature: Steps; daytime: Steps;
};
export type Extras = {
  also_vibration: boolean;
  also_battery: boolean;
  also_hot: boolean;
  also_cells: boolean;
  also_charger: boolean;
  charge_glow: boolean;
  flash_empty: boolean;
  save_battery: boolean;
  idle_min: number;
  mic: "steam" | "headset" | "built_in";
  reconnect: boolean;
};
export type Frame = {
  left: string;
  right: string;
  spin: boolean;
  why: "off" | "on" | "dark" | "idle";
  problem: string | null;
  listening: "music" | "mic" | null;
  heard: number;
  felt: boolean;
  pct: number | null;
  temp: number | null;
  /** The batteries in the controllers. A side that is asleep is missing. `loose`: not charging. */
  cells?: Partial<Record<"left" | "right", { pct: number; loose: boolean }>>;
};
export type Kid = { on: boolean; locked: boolean; open_s: number; wait_s: number; forgot: boolean };
/** The controllers' own settings. Which ones there are depends on the handheld. */
export type Pad = Partial<Record<"rumble" | "rumble_style" | "touchpad" | "touchpad_rumble" | "strength" | "sleep_dark" | "auto_off", string>>;
export type Device = {
  id: string | null; name: string | null; family: string | null; code: string | null; tested: boolean;
  /** Picked in the list. `found` is what the app recognized by itself, `fits`: were parts of it found here? */
  by_hand: boolean; found: string | null; fits: boolean;
};
/** What this handheld can do. The panel shows nothing else. */
export type Can = {
  lights: boolean;
  /** It has lights, but SteamOS does not offer them. */
  missing: boolean;
  looks: string[];
  reacts: string[];
  extras: (keyof Extras)[];
  /** False: its lights remember every change, so they only get a few. */
  drawn: boolean;
  /** Two colors at once? null: the person has to look. */
  sides: boolean | null;
  remap: boolean;
  /** The back buttons that can get another job. */
  back: Partial<Record<"left" | "right", string[]>>;
  /** Also jobs that only InputPlumber can give: Steam's menus, a screenshot, nothing at all. */
  more_jobs: boolean;
  controls: (keyof Pad)[];
  detach: boolean;
};
export const vibrates = (can: Can) => can.controls.includes("strength") || can.controls.includes("rumble");
/** Is there anything for "Vibration and touchpad"? The rest of the controls is under Advanced. */
export const feels = (can: Can) => vibrates(can) || can.controls.includes("touchpad");
/** A game with lights or buttons of its own. */
export type OwnGame = { appid: string; name: string; lights: Lights | null; buttons: boolean };
export type State = {
  version: string;
  supported: boolean;
  model: string | null;
  device: Device;
  can: Can;
  game: { appid: number | null; name: string | null };
  scope: Scope;
  lights: Lights;
  options: Options;
  favorites: { id: string; lights: Lights }[];
  /** The id of the one that looks like the lights now. */
  favorite: string | null;
  buttons: Record<string, string>;
  own: { lights: boolean; buttons: boolean };
  games: OwnGame[];
  extras: Extras;
  home: string;
  /** Is InputPlumber in charge of the controllers? Then it can be started again. */
  reconnect: boolean;
  headset: { state: "off" | "ready" | "other" | "none" | "failed" | "no_sound"; name: string | null };
  sides: boolean | null;
  movie: string;
  movie_files?: string[];
  movies: string[];
  my_movies: string[];
  has_cover: boolean;
  pad: Pad;
  buttons_ok: boolean;
  rivals: { name: string; controls: string }[];
  sister: boolean | null;
  /** Remappy Buttons. null: not installed. */
  heir: boolean | null;
  /** It can be had, and would have something to do here. */
  heir_out: boolean;
  /** It has the back buttons, the vibration and the touchpad now. */
  moved: boolean;
  /** Are they still in this app? */
  buttons_here: boolean;
  frame: Frame;
  kid: Kid;
  /** What the short check found out here: does it work? */
  check: Partial<Record<"lights" | "buttons" | "shake", boolean>>;
  /** The known ways to do it, the usual one first. */
  ways: Record<"lights" | "buttons", string[]>;
  /** Nobody has read the welcome window on this handheld yet. */
  welcome: boolean;
  /** Steamy Power has asked already whether this is the right handheld. */
  asked: boolean;
};
/** The other two apps, as the backend calls them. */
export type Other = "steamy" | "remappy";
export type Download = { error: string } | { error?: undefined; name: string; path: string; version: string; hash: string };
export type Phone = { state: "closed" | "waiting" | "receiving" | "working" | "done" | "failed"; percent: number; url: string | null; kind: string | null };
export type Place = { id: string; name: string; path: string };
export type Backup = { place: string; name: string; saved_at: number; fits: boolean };

export const api = {
  getState: callable<[scope: Scope], State | null>("get_state"),
  getFrame: callable<[], Frame>("get_frame"),
  setLight: callable<[change: Partial<Lights>, scope: Scope], boolean>("set_light"),
  tryLight: callable<[change: Partial<Lights> | null], boolean>("try_light"),
  keepFavorite: callable<[scope: Scope], boolean>("keep_favorite"),
  useFavorite: callable<[id: string, scope: Scope], boolean>("use_favorite"),
  dropFavorite: callable<[id: string], boolean>("drop_favorite"),
  forgetGame: callable<[appid: string], boolean>("forget_game"),
  setButton: callable<[button: string, job: string | null, scope: Scope], boolean>("set_button"),
  likeEveryGame: callable<[what: "lights" | "buttons"], boolean>("like_every_game"),
  setExtra: callable<[name: keyof Extras, value: boolean | number | string], boolean>("set_extra"),
  connectControllers: callable<[], boolean>("connect_controllers"),
  testMic: callable<[on: boolean], boolean>("test_mic"),
  getMic: callable<[], { loud: number; on: boolean; heard: boolean; error: string | null }>("get_mic"),
  sideTest: callable<[answer: boolean | null], boolean>("side_test"),
  stopSideTest: callable<[], boolean>("stop_side_test"),
  readPad: callable<[], Pad>("read_pad"),
  setPad: callable<[name: string, value: string], boolean>("set_pad"),
  setMovie: callable<[choice: string], string | null>("set_movie"),
  openPhone: callable<[], string | null>("open_phone"),
  closePhone: callable<[], boolean>("close_phone"),
  getPhone: callable<[], Phone>("get_phone"),
  takeMovie: callable<[path: string], { error: string | null; kind: string | null }>("take_movie"),
  moviePart: callable<[choice: string, offset: number], string | null>("movie_part"),
  putMovie: callable<[data: string, first: boolean], boolean>("put_movie"),
  finishMovie: callable<[ok: boolean, asItIs: boolean], string | null>("finish_movie"),
  forgetMovie: callable<[choice: string], boolean>("forget_movie"),
  setRunningGame: callable<[appid: number | null, name: string | null], boolean>("set_running_game"),
  setCover: callable<[appid: number, two: [string, string]], boolean>("set_cover"),
  putBack: callable<[], boolean>("put_back"),
  onResume: callable<[], void>("on_resume"),
  checkUpdate: callable<[now: boolean], Found>("check_update"),
  downloadApp: callable<[app: Other | null], Download>("download_app"),
  getBackups: callable<[], { places: Place[]; list: Backup[] }>("get_backups"),
  saveBackup: callable<[place: string, name: string], string | null>("save_backup"),
  restoreBackup: callable<[place: string, name: string], boolean>("restore_backup"),
  deleteBackup: callable<[place: string, name: string], boolean>("delete_backup"),
  kidUnlock: callable<[pin: string], Kid & { how: "open" | "wrong" | "wait" }>("unlock"),
  kidLock: callable<[], boolean>("lock"),
  getMakers: callable<[], Maker[]>("get_makers"),
  pickHandheld: callable<[id: string | null], boolean>("pick_handheld"),
  welcomed: callable<[], boolean>("welcomed"),
  checkLights: callable<[color: string, way: string], boolean>("check_lights"),
  checkButtons: callable<[way: string], boolean>("check_buttons"),
  checkHeard: callable<[], boolean>("check_heard"),
  checkShake: callable<[], boolean>("check_shake"),
  checkAnswer: callable<[part: string, ok: boolean, way: string | null], boolean>("check_answer"),
  checkEnd: callable<[], boolean>("check_end"),
  shareReport: callable<[], { path: string | null; url: string | null }>("share_report"),
};
