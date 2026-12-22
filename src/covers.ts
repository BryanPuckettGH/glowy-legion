// The two strongest colors of a game's cover, for "Colors of the game".
import { api } from "./api";
import { toHex } from "./color";

type Overview = { appid: number };
type AppStore = {
  GetAppOverviewByAppID?: (id: number) => Overview | null;
  GetVerticalCapsuleURLForApp?: (app: Overview) => string;
  GetLandscapeImageURLForApp?: (app: Overview) => string;
};
const W = 40;
const H = 60;
const STEPS = 24;

async function load(url: string): Promise<ImageData> {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${r.status}`);
  const image = await createImageBitmap(await r.blob());
  const c = document.createElement("canvas");
  c.width = W;
  c.height = H;
  const g = c.getContext("2d", { willReadFrequently: true })!;
  g.drawImage(image, 0, 0, W, H);
  image.close();
  return g.getImageData(0, 0, W, H);
}

export function strongest(d: ArrayLike<number>): [string, string] {
  const weight = Array(STEPS).fill(0);
  const soft = Array(STEPS).fill(0);
  for (let i = 0; i < d.length; i += 4) {
    const [r, g, b] = [d[i], d[i + 1], d[i + 2]];
    const max = Math.max(r, g, b);
    const c = max - Math.min(r, g, b);
    if (max < 40 || c < 25) continue;       // black, white and gray say nothing
    const h = max === r ? ((g - b) / c + 6) % 6 : max === g ? (b - r) / c + 2 : (r - g) / c + 4;
    const n = Math.floor((h / 6) * STEPS) % STEPS;
    const w = (c / 255) ** 1.5;
    weight[n] += w;
    soft[n] += (w * c) / max;
  }
  const best = (ok: (n: number) => boolean) => weight.reduce((a, w, n) => (ok(n) && w > (a < 0 ? 0 : weight[a]) ? n : a), -1);
  const color = (n: number) => toHex(((n + 0.5) * 360) / STEPS, Math.min(100, Math.round(60 + (50 * soft[n]) / weight[n])));
  const one = best(() => true);
  if (one < 0) return ["#ffffff", "#8fb4ff"];
  const far = (n: number) => Math.min((n - one + STEPS) % STEPS, (one - n + STEPS) % STEPS) >= 3;
  const two = best(far);
  return [color(one), two >= 0 && weight[two] > weight[one] * 0.05 ? color(two) : toHex((((one + 0.5) * 360) / STEPS + 40) % 360, 80)];
}

export async function sendCover(appid: number) {
  const store = (window as unknown as { appStore?: AppStore }).appStore;
  const app = store?.GetAppOverviewByAppID?.(appid);
  const urls = [
    ...(app ? [store?.GetVerticalCapsuleURLForApp?.(app), store?.GetLandscapeImageURLForApp?.(app)] : []),
    `/assets/${appid}/library_600x900.jpg`,
    `/customimages/${appid}p.png`,
  ];
  for (const url of urls) {
    if (!url) continue;
    try {
      await api.setCover(appid, strongest((await load(url)).data));
      return;
    } catch {
      /* the next address may work */
    }
  }
  console.warn("Glowy Legion: no cover found for this game");
}
