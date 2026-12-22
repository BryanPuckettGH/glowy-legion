// Turns a GIF, a picture or a video into the WebM that Steam plays at startup. It uses
// what Steam's own browser brings along, so nothing has to be installed.
import { webm, type Block } from "./webm";

const W = 1280;
const H = 800;
const FPS = 30;
export const LENGTHS = [5, 10, 15];      // seconds; Steam allows 30, but nobody wants to wait that long
const LONGEST = 15;
const SHORTEST = 4;      // shorter GIFs go round again
const PICTURE = 5;
const RATE = 48000;

/** Paints the moment `t` (seconds). */
type Source = { seconds: number; width: number; height: number; at: (t: number) => Promise<CanvasImageSource>; zoom?: boolean; close: () => void };
type Decoded = { image: VideoFrame };
type Decoder = {
  tracks: { ready: Promise<void>; selectedTrack: { frameCount: number } };
  completed: Promise<void>;
  decode: (o: { frameIndex: number }) => Promise<Decoded>;
  close: () => void;
};

export const canConvert = () => typeof VideoEncoder === "function" && "ImageDecoder" in window;

async function picture(data: Uint8Array, type: string, longest: number): Promise<Source> {
  const Decoder = (window as unknown as { ImageDecoder: new (o: { data: Uint8Array; type: string }) => Decoder }).ImageDecoder;
  const decoder = new Decoder({ data, type });
  await decoder.tracks.ready;
  await decoder.completed;
  const count = decoder.tracks.selectedTrack.frameCount;
  // First how long each picture stays, then one at a time, so a long GIF does not fill the memory.
  const ends: number[] = [];
  let total = 0;
  let current: { n: number; image: VideoFrame } | null = null;
  const load = async (n: number) => {
    if (current?.n === n) return current.image;
    current?.image.close();
    current = null;
    const { image } = await decoder.decode({ frameIndex: n });
    current = { n, image };
    return image;
  };
  for (let n = 0; n < count && total < LONGEST; n++) {
    const ms = (await load(n)).duration ? (current!.image.duration as number) / 1000 : 100;
    total += (ms < 20 ? 100 : ms) / 1000;      // browsers show "as fast as possible" as a tenth of a second
    ends.push(total);
  }
  const { displayWidth: width, displayHeight: height } = await load(0);
  const still = ends.length === 1;
  const seconds = still ? PICTURE : Math.min(longest, total * Math.max(1, Math.ceil(SHORTEST / total)));
  return {
    seconds, width, height, zoom: still,
    at: (t) => load(still ? 0 : Math.max(0, ends.findIndex((e) => t % total < e))),
    close: () => {
      current?.image.close();
      decoder.close();
    },
  };
}

const when = (v: HTMLVideoElement, event: string, seconds = 10) =>
  new Promise<void>((ok, no) => {
    const end = (f: () => void) => () => {
      clearTimeout(timer);
      v.removeEventListener(event, good);
      v.removeEventListener("error", bad);
      f();
    };
    const good = end(ok);
    const bad = end(() => no(new Error(`video: ${v.error?.message ?? event}`)));
    const timer = setTimeout(bad, seconds * 1000);
    v.addEventListener(event, good);
    v.addEventListener("error", bad);
  });

async function openVideo(data: Uint8Array, type: string, page: Document) {
  const url = URL.createObjectURL(new Blob([data as BlobPart], { type }));
  const v = page.createElement("video");
  v.muted = true;
  v.preload = "auto";
  const loaded = when(v, "loadeddata");
  v.src = url;
  try {
    await loaded;
  } catch (e) {
    URL.revokeObjectURL(url);
    throw e;
  }
  return { v, close: () => { v.removeAttribute("src"); URL.revokeObjectURL(url); } };
}

/** Plays the video once and hands out its pictures, pausing whenever we are slower.
 * Jumping to each picture works too, but takes minutes with many videos. It is only
 * used when nothing arrives while playing, as in a window that is not shown. */
async function film(data: Uint8Array, type: string, page: Document, longest: number): Promise<Source> {
  const { v, close } = await openVideo(data, type, page);
  if (!v.videoWidth) throw new Error("no picture in it");
  const length = Number.isFinite(v.duration) ? v.duration : LONGEST;
  const waiting: { t: number; image: VideoFrame }[] = [];
  let now: VideoFrame | null = null;
  let jumping = false;
  let done = false;
  let arrived = () => {};
  const catchNext = () =>
    v.requestVideoFrameCallback((_, m) => {
      if (done || jumping) return;
      waiting.push({ t: m.mediaTime, image: new VideoFrame(v, { timestamp: Math.round(m.mediaTime * 1e6) }) });
      if (waiting.length >= 6) v.pause();
      arrived();
      catchNext();
    });
  catchNext();
  v.playbackRate = 1;
  const next = () =>
    new Promise<boolean>((ok) => {
      const timer = setTimeout(() => ok(false), 2500);
      arrived = () => {
        clearTimeout(timer);
        ok(true);
      };
      v.onended = arrived;
      v.play().catch(() => undefined);
    });
  const jump = async (t: number) => {
    const there = when(v, "seeked");
    v.currentTime = Math.min(t + 0.001, Math.max(0, length - 0.05));
    await there;
    return v;
  };
  return {
    seconds: Math.max(0.5, Math.min(longest, length)), width: v.videoWidth, height: v.videoHeight,
    at: async (t) => {
      if (jumping) return jump(t);
      for (;;) {
        while (waiting.length && (waiting[0].t <= t + 0.001 || !now)) {
          now?.close();
          now = waiting.shift()!.image;
        }
        if (now && (waiting.length || v.ended)) return now;
        if (!(await next())) {
          jumping = true;
          v.pause();
          return jump(t);
        }
        if (v.ended && !waiting.length && !now) throw new Error("no pictures");
      }
    },
    close: () => {
      done = true;
      v.onended = null;
      v.pause();
      now?.close();
      waiting.forEach((w) => w.image.close());
      close();
    },
  };
}

/** The first seconds of the sound, faded out at the end. null: there is none. */
async function sound(data: Uint8Array, seconds: number): Promise<{ blocks: Block[]; opus: Uint8Array } | null> {
  if (typeof AudioEncoder !== "function") return null;
  let buffer: AudioBuffer;
  const room = new OfflineAudioContext(2, Math.ceil(seconds * RATE), RATE);
  try {
    buffer = await room.decodeAudioData(data.slice().buffer as ArrayBuffer);
  } catch {
    return null;
  }
  const player = room.createBufferSource();
  const volume = room.createGain();
  player.buffer = buffer;
  volume.gain.setValueAtTime(1, Math.max(0, seconds - 0.6));
  volume.gain.linearRampToValueAtTime(0, seconds);
  player.connect(volume).connect(room.destination);
  player.start();
  const mixed = await room.startRendering();
  const blocks: Block[] = [];
  let opus: Uint8Array | null = null;
  let failed: unknown = null;
  const encoder = new AudioEncoder({
    output: (chunk, meta) => {
      const about = meta?.decoderConfig?.description;
      if (about) opus = new Uint8Array(ArrayBuffer.isView(about) ? about.buffer.slice(about.byteOffset, about.byteOffset + about.byteLength) : (about as ArrayBuffer));
      const d = new Uint8Array(chunk.byteLength);
      chunk.copyTo(d);
      blocks.push({ track: 2, ms: Math.max(0, Math.round(chunk.timestamp / 1000)), key: true, data: d });
    },
    error: (e) => (failed = e),
  });
  encoder.configure({ codec: "opus", sampleRate: RATE, numberOfChannels: 2, bitrate: 128_000 });
  const step = RATE / 10;
  for (let at = 0; at < mixed.length; at += step) {
    const n = Math.min(step, mixed.length - at);
    const both = new Float32Array(n * 2);
    both.set(mixed.getChannelData(0).subarray(at, at + n), 0);
    both.set(mixed.getChannelData(1).subarray(at, at + n), n);
    const piece = new AudioData({ format: "f32-planar", sampleRate: RATE, numberOfFrames: n, numberOfChannels: 2, timestamp: (at / RATE) * 1e6, data: both });
    encoder.encode(piece);
    piece.close();
  }
  await encoder.flush();
  encoder.close();
  return failed || !opus ? null : { blocks, opus };
}

/** Fits it on the screen. Empty edges show a soft, dark copy instead of black bars. */
function painter() {
  const canvas = document.createElement("canvas");
  const tiny = document.createElement("canvas");
  canvas.width = W;
  canvas.height = H;
  tiny.width = 40;
  tiny.height = 25;
  const g = canvas.getContext("2d", { alpha: false })!;
  const s = tiny.getContext("2d", { alpha: false })!;
  const put = (c: CanvasRenderingContext2D, image: CanvasImageSource, w: number, h: number, cw: number, ch: number, k: number) =>
    c.drawImage(image, (cw - w * k) / 2, (ch - h * k) / 2, w * k, h * k);
  return {
    canvas,
    paint(image: CanvasImageSource, src: Source, t: number) {
      const { width: w, height: h } = src;
      s.fillStyle = "#000";
      s.fillRect(0, 0, 40, 25);
      put(s, image, w, h, 40, 25, Math.max(40 / w, 25 / h));
      g.imageSmoothingEnabled = true;
      g.imageSmoothingQuality = "high";
      g.globalAlpha = 1;
      g.fillStyle = "#000";
      g.fillRect(0, 0, W, H);
      g.globalAlpha = 0.45;
      g.drawImage(tiny, 0, 0, W, H);
      g.globalAlpha = 1;
      const fit = Math.min(W / w, H / h);
      // Tiny pixel art stays crisp instead of turning into fog.
      g.imageSmoothingEnabled = !(fit >= 4 && w <= 160);
      put(g, image, w, h, W, H, fit * (src.zoom ? 1 + 0.05 * (t / src.seconds) : 1));
      const dark = Math.max(1 - t / 0.3, 1 - (src.seconds - t) / 0.5, 0);
      if (dark > 0) {
        g.globalAlpha = Math.min(1, dark);
        g.fillStyle = "#000";
        g.fillRect(0, 0, W, H);
      }
    },
  };
}

/** A WebM that is short enough can stay as it is. */
export async function isReady(data: Uint8Array, page: Document = document, longest = LONGEST): Promise<boolean> {
  const { v, close } = await openVideo(data, "video/webm", page);
  const ok = v.videoWidth > 0 && (!Number.isFinite(v.duration) || v.duration <= longest + 0.5);
  close();
  return ok;
}

export async function convert(data: Uint8Array, kind: string, progress: (percent: number) => void, stop: () => boolean, page: Document = document, longest = LONGEST): Promise<Uint8Array> {
  const moving = kind === "mp4" || kind === "webm";
  const src = await (moving ? film(data, `video/${kind}`, page, longest) : picture(data, `image/${kind}`, longest));
  const blocks: Block[] = [];
  let failed: unknown = null;
  const encoder = new VideoEncoder({
    output: (chunk) => {
      const d = new Uint8Array(chunk.byteLength);
      chunk.copyTo(d);
      blocks.push({ track: 1, ms: Math.round(chunk.timestamp / 1000), key: chunk.type === "key", data: d });
    },
    error: (e) => (failed = e),
  });
  try {
    encoder.configure({ codec: "vp8", width: W, height: H, bitrate: 6_000_000, framerate: FPS });
    const { canvas, paint } = painter();
    const count = Math.round(src.seconds * FPS);
    for (let i = 0; i < count; i++) {
      if (stop()) throw new Error("stopped");
      if (failed) throw failed;
      const t = i / FPS;
      paint(await src.at(t), src, t);
      const frame = new VideoFrame(canvas, { timestamp: Math.round(t * 1e6), duration: Math.round(1e6 / FPS) });
      encoder.encode(frame, { keyFrame: i % (FPS * 3) === 0 });
      frame.close();
      while (encoder.encodeQueueSize > 8) await new Promise((r) => setTimeout(r, 5));
      progress(Math.round((95 * i) / count));
    }
    await encoder.flush();
    if (failed) throw failed;
    const heard = moving ? await sound(data, src.seconds).catch(() => null) : null;
    return webm({ width: W, height: H, ms: src.seconds * 1000, blocks: [...blocks, ...(heard?.blocks ?? [])], opus: heard?.opus });
  } finally {
    if (encoder.state !== "closed") encoder.close();
    src.close();
  }
}
