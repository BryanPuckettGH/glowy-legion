// Handhelds nobody has tried yet: saying so, and making it easy for their owners to help.
import { ConfirmModal, Focusable, showModal } from "@decky/ui";
import { useEffect, useState } from "react";
import { FaHeart, FaLifeRing } from "react-icons/fa";
import { api, type State } from "./api";
import { Code } from "./qr";
import { T } from "./strings";
import { ACCENT, Styles } from "./styles";
import { Item, Press, Row } from "./ui";

const H = T.help;
const SEEN = "glowy-legion:seen:";

function HelpModal({ closeModal, close }: { closeModal?: () => void; close: () => void }) {
  const [got, setGot] = useState<{ path: string | null; url: string | null } | null>(null);
  useEffect(() => {
    let gone = false;
    api.shareReport().then((r) => !gone && setGot(r), () => !gone && setGot({ path: null, url: null }));
    return () => {
      gone = true;
    };
  }, []);
  const leave = () => {
    (closeModal ?? close)();
    void api.closePhone().catch(() => undefined);
  };
  return (
    <ConfirmModal bAlertDialog strTitle={H.title} strOKButtonText={T.done} onOK={leave} onCancel={leave} closeModal={() => undefined}>
      <div className="gl gl-scroll">
        <Styles />
        {!got && <div className="gl-big">{H.working}</div>}
        {got && !got.path && <div className="gl-big">{H.failed}</div>}
        {got?.path && (
          <div className="gl-phone">
            {got.url && <Code text={got.url} />}
            <div>
              <div className="gl-big">{got.url ? H.scan : H.saved}</div>
              {got.url && <ol className="gl-how">{H.steps.map((t) => <li key={t}><span>{t}</span></li>)}</ol>}
              <div className="gl-note" style={{ marginTop: 12 }}>{got.url ? H.file : H.noNetwork}</div>
              <div className="gl-address small">{got.path}</div>
              <div className="gl-note" style={{ marginTop: 10 }}>{H.inside}</div>
            </div>
          </div>
        )}
      </div>
    </ConfirmModal>
  );
}

export function openHelp() {
  const modal: { Close: () => void } = showModal(<HelpModal close={() => modal.Close()} />, window, { strTitle: H.title });
}

export const HelpRow = () => (
  <Row>
    <Item opens icon={<FaLifeRing size={15} color={ACCENT} />} title={H.open} text={H.openHelp} press={openHelp} />
  </Row>
);

/** On a handheld that only a simulated copy of was ever tried. Goes away when read. */
export function FirstOne({ state }: { state: State }) {
  const { device } = state;
  const key = SEEN + device.id;
  const [seen, setSeen] = useState(() => localStorage.getItem(key) !== null);
  if (device.tested || seen || !device.name) return null;
  const done = () => {
    localStorage.setItem(key, "1");
    setSeen(true);
  };
  return (
    <Row>
      <div className="gl-first">
        <b><FaHeart size={12} />{H.first(device.name)}</b>
        <span>{H.firstText}</span>
        <Focusable className="gl-buttons" flow-children="horizontal">
          <Press on onPress={openHelp}>{H.tell}</Press>
          <Press onPress={done}>{H.ok}</Press>
        </Focusable>
      </div>
    </Row>
  );
}

/** On a handheld this app does not know at all. */
export function Unknown() {
  return (
    <Row>
      <div className="gl-first">
        <b><FaHeart size={12} />{T.unknown.title}</b>
        <span>{T.unknown.text}</span>
        <Focusable className="gl-buttons">
          <Press on onPress={openHelp}>{T.unknown.press}</Press>
        </Focusable>
      </div>
    </Row>
  );
}
