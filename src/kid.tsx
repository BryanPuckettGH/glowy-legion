// Kid Mode is switched on in Steamy Legion. The same PIN opens this app.
import { ConfirmModal, Focusable, showModal } from "@decky/ui";
import { useEffect, useState } from "react";
import { FaBackspace, FaLock, FaLockOpen } from "react-icons/fa";
import { api, type Kid } from "./api";
import { T } from "./strings";
import { Styles } from "./styles";
import { Press, Row, Tap } from "./ui";

const K = T.kid;
const PIN = 4;
const KEYS = ["1", "2", "3", "4", "5", "6", "7", "8", "9"];
const minutes = (s: number) => (s < 90 ? K.seconds(s) : K.minutes(Math.ceil(s / 60)));

function KidModal({ kid, closeModal, close, done }: { kid: Kid; closeModal?: () => void; close: () => void; done: () => void }) {
  const [typed, setTyped] = useState("");
  const [note, setNote] = useState<string | null>(null);
  const [left, setLeft] = useState(kid.wait_s);
  const [forgot, setForgot] = useState(kid.forgot);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    if (left <= 0) return;
    const timer = setTimeout(() => setLeft(left - 1), 1000);
    return () => clearTimeout(timer);
  }, [left]);
  const leave = () => {
    (closeModal ?? close)();
    done();
  };
  const press = async (d: string) => {
    if (busy) return;
    const next = typed + d;
    if (next.length < PIN) return setTyped(next);
    setTyped("");
    setBusy(true);
    try {
      const r = await api.kidUnlock(next);
      setLeft(r.wait_s);
      setForgot(r.forgot);
      if (r.how === "open") return leave();
      setNote(r.how === "wrong" && !r.wait_s ? K.wrong : null);
    } catch (e) {
      console.error("Glowy Legion: Kid Mode failed", e);
      setNote(K.failed);
    } finally {
      setBusy(false);
    }
  };
  return (
    <ConfirmModal bAlertDialog strTitle={K.title} strOKButtonText={T.cancel} onOK={leave} onCancel={leave} closeModal={() => undefined}>
      <div className="gl gl-scroll">
        <Styles />
        <div className="gl-note">{K.text}</div>
        {left > 0 ? (
          <div className="gl-big" style={{ textAlign: "center", margin: "24px 0" }}>{K.wait(minutes(left))}</div>
        ) : (
          <>
            <div className="gl-dots">
              {Array.from({ length: PIN }, (_, i) => (
                <span key={i} className={i < typed.length ? "on" : ""} />
              ))}
            </div>
            <Focusable className="gl-pad" flow-children="grid">
              {KEYS.map((d) => (
                <Press key={d} onPress={() => void press(d)}>
                  {d}
                </Press>
              ))}
              <span />
              <Press onPress={() => void press("0")}>0</Press>
              <Press onPress={() => setTyped(typed.slice(0, -1))}>
                <FaBackspace />
              </Press>
            </Focusable>
          </>
        )}
        {note && <div className="gl-note" style={{ color: "#ffa64d", textAlign: "center" }}>{note}</div>}
        {forgot && <div className="gl-note" style={{ textAlign: "center", marginTop: 8 }}>{K.forgot}</div>}
      </div>
    </ConfirmModal>
  );
}

export function openPin(kid: Kid, done: () => void) {
  const modal: { Close: () => void } = showModal(<KidModal kid={kid} close={() => modal.Close()} done={done} />, window, { strTitle: K.title });
}

/** At the very top while Kid Mode is on. */
export function KidBanner({ kid, refresh }: { kid: Kid; refresh: () => void }) {
  if (!kid.on) return null;
  const press = () => (kid.locked ? openPin(kid, refresh) : void api.kidLock().then(refresh, refresh));
  return (
    <Row>
      <Tap className={`gl-kid${kid.locked ? "" : " open"}`} press={press}>
        {kid.locked ? <FaLock /> : <FaLockOpen />}
        <span style={{ flex: 1 }}>
          {kid.locked ? K.on : K.open(minutes(kid.open_s))}
          <small>{kid.locked ? K.onHelp : K.lockNow}</small>
        </span>
      </Tap>
    </Row>
  );
}
