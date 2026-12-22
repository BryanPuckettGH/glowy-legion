// What Steam itself knows. None of this is promised by Steam, so each question can go unanswered.

/** Steam's own word for something, so that people find it in its settings. */
export function steamWord(token: string, ours: string): string {
  try {
    return window.LocalizationManager.LocalizeString(`#${token}`, true) || ours;
  } catch {
    return ours;
  }
}

/** Why Steam does not play our movie, which is in its folder under these names: another one was
 * picked in its settings, or it draws one by chance. */
export function otherMovie(ours: string[]): "picked" | "shuffle" | null {
  try {
    const s = window.settingsStore.m_ClientSettings as unknown as { startup_movie_shuffle?: boolean; startup_movie_local_path?: string };
    const picked = s.startup_movie_local_path;
    return s.startup_movie_shuffle ? "shuffle" : picked && !ours.includes(picked.split("/").pop() ?? "") ? "picked" : null;
  } catch {
    return null;
  }
}

const LEFT_STICK_CLICK = 25;
type Input = {
  RegisterForControllerInputMessages?: (heard: (controller: number, button: number, down: boolean) => void) => { unregister: () => void } | undefined;
  IdentifyController?: (controller: number) => unknown;
};
const input = () => (window as unknown as { SteamClient?: { Input?: Input } }).SteamClient?.Input;
let controller = 0;      // the one that was used last

/** Tells when the left stick is clicked. Returns what stops it. */
export function onStickClick(clicked: () => void): () => void {
  try {
    const heard = input()?.RegisterForControllerInputMessages?.((from, button, down) => {
      if (typeof from === "number") controller = from;
      if (button === LEFT_STICK_CLICK && down) clicked();
    });
    return () => heard?.unregister();
  } catch {
    return () => undefined;
  }
}

/** The same as "Test Rumble" in Steam's controller settings. False if Steam has no such thing. */
export function shakeBySteam(): boolean {
  try {
    const shake = input()?.IdentifyController;
    shake?.(controller);
    return !!shake;
  } catch {
    return false;
  }
}
