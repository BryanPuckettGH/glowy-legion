import { FileSelectionType, openFilePicker } from "@decky/api";
import { ConfirmModal, Focusable, Navigation, showModal } from "@decky/ui";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { FaDesktop, FaFilm, FaMobileAlt, FaPlus, FaRandom, FaSteamSymbol } from "react-icons/fa";
import { api, type State } from "./api";
import { canConvert, convert, isReady, LENGTHS } from "./convert";
import { Code } from "./qr";
import { otherMovie, steamWord } from "./steam";
import { T } from "./strings";
import { Styles } from "./styles";
import { Card, Item, Note, Press, Row, Tabs, type Act } from "./ui";

const M = T.movies;
const MINE = "my/";
const PIECE = 384 * 1024 - (384 * 1024) % 3;     // whole groups of three, so the pieces fit together
const problem = (code: string | null) => M.errors[code ?? ""] ?? M.errors.failed;

function fromBase64(text: string) {
  const raw = atob(text);
  const out = new Uint8Array(raw.length);
  for (let i = 0; i < raw.length; i++) out[i] = raw.charCodeAt(i);
  return out;
}

function toBase64(data: Uint8Array) {
  let raw = "";
  for (let i = 0; i < data.length; i += 0x8000) raw += String.fromCharCode(...data.subarray(i, i + 0x8000));
  return btoa(raw);
}

async function read(choice: string): Promise<Uint8Array> {
  const parts: Uint8Array[] = [];
  let size = 0;
  for (;;) {
    const text = await api.moviePart(choice, size);
    if (text === null) throw new Error("the file is gone");
    if (!text) break;
    parts.push(fromBase64(text));
    size += parts[parts.length - 1].length;
  }
  const out = new Uint8Array(size);
  let at = 0;
  for (const p of parts) {
    out.set(p, at);
    at += p.length;
  }
  return out;
}

/** The file that has just arrived becomes a startup movie. Returns an error code or null. */
async function make(kind: string, longest: number, page: Document, progress: (p: number) => void, stop: () => boolean): Promise<string | null> {
  try {
    const data = await read("incoming");
    if (kind === "webm" && (await isReady(data, page, longest))) return await api.finishMovie(true, true);
    if (!canConvert()) throw new Error("Steam's browser cannot make videos here");
    const movie = await convert(data, kind, progress, stop, page, longest);
    if (stop()) return null;
    for (let at = 0; at < movie.length; at += PIECE) {
      if (!(await api.putMovie(toBase64(movie.subarray(at, at + PIECE)), at === 0))) throw new Error("it could not be saved");
    }
    return await api.finishMovie(true, false);
  } catch (e) {
    if (stop()) return null;
    console.error("Glowy Legion: no movie from this file", e);
    await api.finishMovie(false, false).catch(() => undefined);
    return "failed";
  }
}

type Step = { at: "start" } | { at: "phone"; url: string } | { at: "receiving"; percent: number } | { at: "making"; percent: number | null } | { at: "ready" } | { at: "closed" };

function AddModal({ home, here, closeModal, close, done }: { home: string; here: string; closeModal?: () => void; close: () => void; done: () => void }) {
  const [step, setStep] = useState<Step>({ at: "start" });
  const [note, setNote] = useState<string | null>(null);
  const box = useRef<HTMLDivElement>(null);
  const gone = useRef(false);
  const [longest, setLongest] = useState(15);
  const length = useRef(15);
  length.current = longest;
  const leave = () => {
    gone.current = true;
    (closeModal ?? close)();
    void api.closePhone().then(done, done);
  };
  useEffect(() => () => void (gone.current = true), []);
  const work = async (kind: string) => {
    setNote(null);
    setStep({ at: "making", percent: null });
    const error = await make(kind, length.current, box.current?.ownerDocument ?? document, (percent) => setStep({ at: "making", percent }), () => gone.current);
    if (gone.current) return;
    if (error) setNote(problem(error));
    setStep(error ? { at: "start" } : { at: "ready" });
  };
  const phone = async () => {
    setNote(null);
    const url = await api.openPhone();
    if (gone.current) return void api.closePhone();
    if (!url) return setNote(M.noNetwork);
    setStep({ at: "phone", url });
    while (!gone.current) {
      await new Promise((r) => setTimeout(r, 500));
      const p = await api.getPhone();
      if (gone.current) return;
      if (p.state === "receiving") setStep({ at: "receiving", percent: p.percent });
      else if (p.state === "working" && p.kind) return work(p.kind);
      else if (p.state === "closed") return setStep({ at: "closed" });
      else {
        setNote(p.state === "failed" ? M.errors.wrong_kind : null);
        setStep({ at: "phone", url });
      }
    }
  };
  const device = async () => {
    setNote(null);
    let path: string;
    try {
      path = (await openFilePicker(FileSelectionType.FILE, `${home}/Downloads`, true, true, undefined, ["gif", "webm", "mp4", "mov", "m4v", "png", "jpg", "jpeg", "webp"], false, false)).realpath;
    } catch {
      return;      // nothing was picked
    }
    const r = await api.takeMovie(path);
    if (r.error || !r.kind) return setNote(problem(r.error));
    await work(r.kind);
  };
  const run = (job: () => Promise<unknown>) =>
    void job().catch((e) => {
      console.error("Glowy Legion: adding a movie failed", e);
      setStep({ at: "start" });
      setNote(M.errors.failed);
    });
  return (
    <ConfirmModal bAlertDialog strTitle={M.addTitle} strOKButtonText={step.at === "ready" ? T.done : T.cancel} onOK={leave} onCancel={leave} closeModal={() => undefined}>
      <div className="gl gl-scroll" ref={box}>
        <Styles />
        {step.at === "start" && (
          <>
            <Focusable className="gl-picks" flow-children="row">
              <Card on={false} icon={<FaMobileAlt />} title={M.phone} text={M.phoneHelp} pick={() => run(phone)} />
              <Card on={false} icon={<FaDesktop />} title={M.device} text={M.deviceHelp} pick={() => run(device)} />
            </Focusable>
            <div className="gl-metric-label" style={{ marginTop: 14 }}>{M.longest}</div>
            <Tabs list={LENGTHS.map((n) => [String(n), M.second(n)])} now={String(longest)} pick={(n) => setLongest(Number(n))} />
            <div className="gl-note">{M.longestHelp} {M.how}</div>
          </>
        )}
        {step.at === "phone" && (
          <div className="gl-phone">
            <Code text={step.url} />
            <div>
              <div className="gl-big">{M.scan}</div>
              <ol className="gl-how">{M.steps(here).map((t) => <li key={t}><span>{t}</span></li>)}</ol>
              <div style={{ height: 12 }} />
              <div className="gl-note">{M.orType}</div>
              <div className="gl-address">{step.url}</div>
            </div>
          </div>
        )}
        {(step.at === "receiving" || step.at === "making") && (
          <>
            <div className="gl-big">{step.at === "receiving" ? M.receiving(step.percent) : step.percent === null ? M.reading : M.making(here, step.percent)}</div>
            <div className="gl-progress">
              <div style={{ width: `${step.percent ?? 2}%` }} />
            </div>
            <div className="gl-note">{M.stay}</div>
          </>
        )}
        {step.at === "closed" && <div className="gl-big">{M.closed}</div>}
        {step.at === "ready" && <div className="gl-big">{M.ready}</div>}
        {note && <div className="gl-note" style={{ color: "#ffb86b", marginTop: 12 }}>{note}</div>}
      </div>
    </ConfirmModal>
  );
}

function WatchModal({ choice, inUse, locked, closeModal, close, use, remove }: {
  choice: string; inUse: boolean; locked: boolean; closeModal?: () => void; close: () => void; use: () => void; remove: () => void;
}) {
  const [url, setUrl] = useState<string | null>(null);
  const [sure, setSure] = useState(false);
  const mine = choice.startsWith(MINE);
  const name = mine ? choice.slice(MINE.length) : choice;
  useEffect(() => {
    let made: string | null = null;
    let gone = false;
    read(choice).then(
      (d) => {
        if (gone) return;
        made = URL.createObjectURL(new Blob([d as BlobPart], { type: "video/webm" }));
        setUrl(made);
      },
      (e) => console.error("Glowy Legion: cannot show the movie", e),
    );
    return () => {
      gone = true;
      if (made) URL.revokeObjectURL(made);
    };
  }, [choice]);
  const leave = closeModal ?? close;
  const and = (job: () => void) => () => {
    leave();
    job();
  };
  return (
    <ConfirmModal strTitle={name} strOKButtonText={inUse ? T.done : M.use} strCancelButtonText={T.close} bAlertDialog={inUse} onOK={inUse ? leave : and(use)} onCancel={leave} closeModal={() => undefined}>
      <div className="gl gl-scroll">
        <Styles />
        {url ? <video className="gl-video" src={url} autoPlay loop controls={false} /> : <div className="gl-video" />}
        {mine && !locked && (
          <Focusable className="gl-buttons">
            <Press onPress={sure ? and(remove) : () => setSure(true)}>{sure ? M.sure : M.remove}</Press>
          </Focusable>
        )}
      </div>
    </ConfirmModal>
  );
}

/** Small pictures of our own three movies. */
const POSTERS: Record<string, ReactNode> = {
  Glow: (
    <svg viewBox="0 0 54 34">
      <rect width="54" height="34" fill="#0b0814" />
      <circle cx="22" cy="17" r="8" fill="none" stroke="#a78bfa" strokeWidth="2.4" />
      <circle cx="32" cy="17" r="8" fill="none" stroke="#f472b6" strokeWidth="2.4" />
    </svg>
  ),
  Aurora: (
    <svg viewBox="0 0 54 34">
      <rect width="54" height="34" fill="#050c1a" />
      <path d="M0 17 Q13 8 27 15 T54 11 V22 Q40 17 27 23 T0 25Z" fill="#1fd8a0" opacity=".75" />
      <path d="M0 9 Q15 3 28 8 T54 4 V11 Q40 8 28 14 T0 17Z" fill="#8b5cf6" opacity=".7" />
      <path d="M0 34 L12 25 L22 30 L35 23 L54 32 V34Z" fill="#02060c" />
    </svg>
  ),
  Rocket: (
    <svg viewBox="0 0 54 34" shapeRendering="crispEdges">
      <rect width="54" height="34" fill="#1f1140" />
      <path d="M26 5h2v3h2v12h-6V8h2z" fill="#f3f0ff" />
      <path d="M25 11h4v3h-4z" fill="#5ec8ff" />
      <path d="M22 16h2v6h-2zM30 16h2v6h-2z" fill="#f472b6" />
      <path d="M25 21h4v4h-1v3h-2v-3h-1z" fill="#ffb13c" />
      <path d="M8 8h2v2H8zM43 13h2v2h-2zM13 25h2v2h-2zM46 27h2v2h-2z" fill="#cfc4ff" />
    </svg>
  ),
};

/** For the drawn screen at the top. */
export const poster = (choice: string) => POSTERS[choice] ?? null;
export const movieName = (choice: string) => (choice === "steam" ? M.steam : choice === "shuffle" ? M.shuffle : choice.replace(MINE, ""));

export function MovieList({ state, act }: { state: State; act: Act }) {
  const [note, setNote] = useState<string | null>(null);
  const use = (choice: string) =>
    void act(async () => {
      const error = await api.setMovie(choice);
      setNote(error ? problem(error) : null);
      return error !== "locked";
    });
  const watch = (choice: string) => {
    const modal: { Close: () => void } = showModal(
      <WatchModal choice={choice} inUse={state.movie === choice} locked={state.kid.locked} close={() => modal.Close()} use={() => use(choice)} remove={() => void act(() => api.forgetMovie(choice))} />,
      window, { strTitle: movieName(choice) });
  };
  const add = () =>
    void act(async () => {
      const modal: { Close: () => void } = showModal(
        <AddModal home={state.home} here={state.device.name ?? T.thisOne} close={() => modal.Close()} done={() => void act(() => Promise.resolve())} />, window, { strTitle: M.addTitle });
    });
  const item = (choice: string, poster: ReactNode, press: () => void, text?: string) => (
    <Item key={choice} on={state.movie === choice} icon={<span className="gl-poster">{poster}</span>} title={movieName(choice)} text={text} press={press} />
  );
  const other = state.movie !== "steam" && otherMovie(state.movie_files ?? []);
  const openSettings = () => {
    Navigation.CloseSideMenus?.();
    Navigation.Navigate("/settings/customization");
  };
  return (
    <>
      <Note>{M.about(state.device.name ?? T.thisOne)}</Note>
      <Row>
        <Item opens icon={<span className="gl-poster"><FaPlus /></span>} title={M.add} text={M.addHelp} press={add} />
        {state.my_movies.map((n) => item(MINE + n, <FaFilm />, () => watch(MINE + n), M.watch))}
        {state.movies.map((n) => item(n, POSTERS[n] ?? <FaFilm />, () => watch(n), M.watch))}
        {item("shuffle", <FaRandom />, () => use("shuffle"), M.shuffleHelp)}
        {item("steam", <FaSteamSymbol size={18} />, () => use("steam"))}
      </Row>
      {note && <Note warn>{note}</Note>}
      {other && (
        <Row>
          <Item opens icon={<FaSteamSymbol size={18} color="#ffb86b" />} title={M.other} press={openSettings}
            text={other === "shuffle" ? M.otherShuffle(steamWord("Settings_Customization_StartupVideo_Shuffle", M.steamShuffle)) : M.otherPicked(steamWord("Settings_Customization_StartupVideo", M.title))} />
        </Row>
      )}
    </>
  );
}
