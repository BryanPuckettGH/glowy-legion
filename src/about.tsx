import { ConfirmModal, Navigation, showModal } from "@decky/ui";
import type { ReactNode } from "react";
import { FaFilm, FaGamepad, FaGithub, FaLightbulb, FaWaveSquare } from "react-icons/fa";
import type { State } from "./api";
import { GlowyLogo, SteamyLogo } from "./logo";
import { CoffeeCard } from "./coffee";
import { T } from "./strings";
import { Styles } from "./styles";
import { Tap } from "./ui";
import { useSister } from "./update";

const A = T.about;
const ICONS: Record<string, ReactNode> = { lights: <FaLightbulb />, calm: <FaLightbulb />, remap: <FaGamepad />, controls: <FaWaveSquare />, movie: <FaFilm /> };

/** Closes whatever is open and shows the page in Steam's browser. */
export function openWeb(address: string) {
  Navigation.CloseSideMenus?.();
  Navigation.NavigateToExternalWeb(`https://${address}`);
}

/** The other app: get it, or open it. */
export function SisterCard({ installed, before }: { installed: boolean | null; before?: () => void }) {
  const { press, label, note } = useSister(installed, before);
  return (
    <>
      <Tap className="gl-item" press={press}>
        <SteamyLogo size={38} />
        <span className="grow">
          {T.sister.name}
          <small>{T.sister.what}</small>
        </span>
        <span className="gl-chip">{label}</span>
      </Tap>
      {note && <div className="gl-note" style={{ paddingBottom: 6 }}>{note}</div>}
    </>
  );
}

function AboutModal({ state, closeModal, close }: { state: State; closeModal?: () => void; close: () => void }) {
  const { can, device, version, sister } = state;
  // On a handheld we don't know, everything the app could do elsewhere.
  const points = !state.supported ? ["lights", "remap", "movie"] : [
    ...(can.lights ? [can.drawn ? "lights" : "calm"] : []), ...(can.remap ? ["remap"] : can.controls.length ? ["controls"] : []), "movie"];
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
            <div className="gl-note" style={{ marginTop: 6 }}>{A.what}</div>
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
        <SisterCard installed={sister} before={leave} />
        <CoffeeCard wide before={leave} />
        <Tap className="gl-credit gl-credit-card" press={visit}>
          <FaGithub size={22} />
          <div>
            {T.credit.by}
            <small>{T.credit.link}</small>
          </div>
        </Tap>
        <div className="gl-note" style={{ textAlign: "center", marginTop: 10 }}>{A.thanks}</div>
      </div>
    </ConfirmModal>
  );
}

export function openAbout(state: State) {
  const modal: { Close: () => void } = showModal(<AboutModal state={state} close={() => modal.Close()} />, window, { strTitle: A.title });
}
