// A look at what the microphone hears. The sound itself never comes here, only how loud it is.
import { ConfirmModal, showModal } from "@decky/ui";
import { useEffect, useState } from "react";
import { FaMicrophone } from "react-icons/fa";
import { api } from "./api";
import { T } from "./strings";
import { ACCENT, Styles } from "./styles";

const A = T.advanced;
const HEARD = 0.35;

function MicTest({ closeModal, close }: { closeModal?: () => void; close: () => void }) {
  const [loud, setLoud] = useState(0);
  const [hears, setHears] = useState(false);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let open = true;
    const listen = async () => {
      try {
        if (!(await api.testMic(true))) throw new Error("refused");
        while (open) {
          const m = await api.getMic();
          if (!open) return;
          setLoud(m.loud);
          if (m.loud > HEARD) setHears(true);
          setFailed(!!m.error);
          await new Promise((r) => setTimeout(r, 100));
        }
      } catch (e) {
        console.error("Glowy Legion: microphone test failed", e);
        if (open) setFailed(true);
      }
    };
    void listen();
    return () => {
      open = false;
      void api.testMic(false).catch(() => undefined);
    };
  }, []);
  const leave = closeModal ?? close;
  return (
    <ConfirmModal bAlertDialog strTitle={A.micTitle} strOKButtonText={T.close} onOK={leave} onCancel={leave} closeModal={() => undefined}>
      <div className="gl">
        <Styles />
        <div className="gl-note">{A.micText}</div>
        <div className="gl-mic">
          <FaMicrophone size={26} color={hears ? ACCENT : undefined} />
          <div><span style={{ width: `${Math.round(loud * 100)}%` }} /></div>
        </div>
        <div className="gl-big" style={{ textAlign: "center" }}>{failed ? A.micFailed : hears ? A.micHears : A.micQuiet}</div>
        <div className="gl-note" style={{ textAlign: "center" }}>{A.micSafe}</div>
      </div>
    </ConfirmModal>
  );
}

export function openMicTest() {
  const modal: { Close: () => void } = showModal(<MicTest close={() => modal.Close()} />, window, { strTitle: A.micTitle });
}
