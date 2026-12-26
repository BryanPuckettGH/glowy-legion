import { ConfirmModal, Navigation, showModal } from "@decky/ui";
import type { ReactNode } from "react";
import { FaFilm, FaGamepad, FaGithub, FaLightbulb, FaMicrophone, FaWaveSquare } from "react-icons/fa";
import { feels, type Other, type State } from "./api";
import { GlowyLogo, RemappyLogo, SteamyLogo } from "./logo";
import { CoffeeCard } from "./coffee";
import { T } from "./strings";
import { Styles } from "./styles";
import { Tap } from "./ui";
import { useOther } from "./update";

const A = T.about;
const ICONS: Record<string, ReactNode> = { lights: <FaLightbulb />, calm: <FaLightbulb />, remap: <FaGamepad />, controls: <FaWaveSquare />, movie: <FaFilm />, mic: <FaMicrophone /> };

/** Closes whatever is open and shows the page in Steam's browser. */
export function openWeb(address: string) {
  Navigation.CloseSideMenus?.();
  Navigation.NavigateToExternalWeb(`https://${address}`);
}

const OTHERS = { steamy: { words: T.sister, Logo: SteamyLogo }, remappy: { words: T.heir, Logo: RemappyLogo } };

/** Another app of the family: get it, or open it. */
export function AppCard({ app, installed, before, text }: { app: Other; installed: boolean | null; before?: () => void; text?: string }) {
  const { press, label, note } = useOther(app, installed, before);
  const { words, Logo } = OTHERS[app];
  return (
    <>
      <Tap className="gl-item" press={press}>
        <Logo size={38} />
        <span className="grow">
          {words.name}
          <small>{text ?? words.what}</small>
        </span>
        <span className="gl-chip">{label}</span>
      </Tap>
      {note && <div className="gl-note" style={{ paddingBottom: 6 }}>{note}</div>}
    </>
  );
}

function AboutModal({ state, closeModal, close }: { state: State; closeModal?: () => void; close: () => void }) {
  const { can, device, version, sister, heir, buttons_here } = state;
  const points = [
    ...(can.lights ? [can.drawn ? "lights" : "calm"] : []), ...(!buttons_here ? [] : can.remap ? ["remap"] : feels(can) ? ["controls"] : []), "movie", ...(can.lights && buttons_here ? [] : ["mic"])];
  const leave = closeModal ?? close;
  const visit = () => {
    leave();
    openWeb(T.credit.link);
  };
  return (
    <ConfirmModal bAlertDialog strTitle="" strOKButtonText={T.close} onOK={leave} onCancel={leave} closeModal={() => undefined}>
      <div className="gl gl-scroll">
        <Styles />
        <div className="gl-about-top">
          <GlowyLogo size={84} />
          <div>
            <div className="gl-about-name">{T.name}</div>
            <span className="gl-chip">{A.version(version)}{state.supported && device.name ? ` · ${device.name}` : ""}</span>
            <div className="gl-note" style={{ marginTop: 6 }}>{can.lights ? A.what : A.whatDark}</div>
          </div>
        </div>
        <div className="gl-about-list">
          {points.map((id) => (
            <div key={id} className="gl-about-point">
              <span>{ICONS[id]}</span>
              <div>
                {A.points[id][0]}
                <small>{A.points[id][1]}</small>
              </div>
            </div>
          ))}
        </div>
        <div className="gl-metric-label" style={{ marginBottom: 6 }}>{A.sister}</div>
        <AppCard app="steamy" installed={sister} before={leave} />
        {(heir !== null || state.heir_out) && <AppCard app="remappy" installed={heir} before={leave} />}
        <div className="gl-note" style={{ margin: "10px 0" }}>
          <div>{A.contact} <b style={{ color: "#fff" }}>{T.credit.mail}</b></div>
          <div style={{ marginTop: 8 }}>{A.count}</div>
        </div>
        <CoffeeCard wide before={leave} />
        <Tap className="gl-credit gl-credit-card" press={visit}>
          <FaGithub size={22} />
          <div>
            {T.credit.by}
            <small>{T.credit.link}</small>
          </div>
        </Tap>
        <div className="gl-note" style={{ textAlign: "center", marginTop: 10 }}>{A.thanks} {A.translated}</div>
      </div>
    </ConfirmModal>
  );
}

export function openAbout(state: State) {
  const modal: { Close: () => void } = showModal(<AboutModal state={state} close={() => modal.Close()} />, window, { strTitle: A.title });
}
