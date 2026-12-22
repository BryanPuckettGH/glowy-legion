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
