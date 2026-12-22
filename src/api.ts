import { callable } from "@decky/api";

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
};
export type Extras = {
  also_vibration: boolean;
  also_battery: boolean;
  also_hot: boolean;
  also_charger: boolean;
  charge_glow: boolean;
  save_battery: boolean;
  idle_min: number;
  headset_mic: boolean;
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
};
export type Kid = { on: boolean; locked: boolean; open_s: number; wait_s: number; forgot: boolean };
export type Pad = Partial<Record<"rumble" | "rumble_style" | "touchpad" | "touchpad_rumble", string>>;
export type State = {
  version: string;
  supported: boolean;
  model: string | null;
  game: { appid: number | null; name: string | null };
  scope: Scope;
  lights: Lights;
  buttons: Record<string, string>;
  own: { lights: boolean; buttons: boolean };
  extras: Extras;
  home: string;
  headset: { state: "off" | "ready" | "other" | "none" | "failed" | "no_sound"; name: string | null };
  sides: boolean | null;
  movie: string;
  movies: string[];
  my_movies: string[];
  has_cover: boolean;
  pad: Pad;
  buttons_ok: boolean;
  rivals: { name: string; controls: string }[];
  sister: boolean | null;
  frame: Frame;
  kid: Kid;
};
export type UpdateCheck = { latest: string | null; available: boolean; error: string | null };
export type Download = { error: string } | { error?: undefined; name: string; path: string; version: string; hash: string };
export type Phone = { state: "closed" | "waiting" | "receiving" | "working" | "done" | "failed"; percent: number; url: string | null; kind: string | null };
export type Place = { id: string; name: string; path: string };
export type Backup = { place: string; name: string; saved_at: number; fits: boolean };

export const api = {
  getState: callable<[scope: Scope], State>("get_state"),
  getFrame: callable<[], Frame>("get_frame"),
  setLight: callable<[change: Partial<Lights>, scope: Scope], boolean>("set_light"),
  tryLight: callable<[change: Partial<Lights> | null], boolean>("try_light"),
  setButton: callable<[button: string, job: string | null, scope: Scope], boolean>("set_button"),
  likeEveryGame: callable<[what: "lights" | "buttons"], boolean>("like_every_game"),
  setExtra: callable<[name: keyof Extras, value: boolean | number], boolean>("set_extra"),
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
  checkUpdate: callable<[now: boolean], UpdateCheck>("check_update"),
  downloadApp: callable<[sister: boolean], Download>("download_app"),
  getBackups: callable<[], { places: Place[]; list: Backup[] }>("get_backups"),
  saveBackup: callable<[place: string, name: string], string | null>("save_backup"),
  restoreBackup: callable<[place: string, name: string], boolean>("restore_backup"),
  deleteBackup: callable<[place: string, name: string], boolean>("delete_backup"),
  kidUnlock: callable<[pin: string], Kid & { how: "open" | "wrong" | "wait" }>("unlock"),
  kidLock: callable<[], boolean>("lock"),
  saveReport: callable<[], string | null>("save_report"),
};
