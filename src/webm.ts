// A small WebM writer: one VP8 track, and one Opus track if there is sound.
// Only what a startup movie needs. Format: https://www.matroska.org/technical/elements.html

export type Block = { track: 1 | 2; ms: number; key: boolean; data: Uint8Array };

const concat = (parts: Uint8Array[]) => {
  const out = new Uint8Array(parts.reduce((n, p) => n + p.length, 0));
  let at = 0;
  for (const p of parts) {
    out.set(p, at);
    at += p.length;
  }
  return out;
};

const bytes = (n: number, width?: number) => {
  const out: number[] = [];
  while (n > 0 || out.length < (width ?? 1)) {
    out.unshift(n % 256);
    n = Math.floor(n / 256);
  }
  return new Uint8Array(out);
};

/** An element: its number, its size in eight bytes, its content. */
const el = (id: number, ...content: (Uint8Array | number | string)[]) => {
  const body = concat(content.map((c) => (typeof c === "number" ? bytes(c) : typeof c === "string" ? new TextEncoder().encode(c) : c)));
  const size = bytes(body.length, 8);
  size[0] = 0x01;
  return concat([bytes(id), size, body]);
};

const float = (v: number) => {
  const b = new Uint8Array(8);
  new DataView(b.buffer).setFloat64(0, v);
  return b;
};

export function webm(o: { width: number; height: number; ms: number; blocks: Block[]; opus?: Uint8Array }): Uint8Array {
  const tracks = [el(0xae, el(0xd7, 1), el(0x73c5, 1), el(0x83, 1), el(0x86, "V_VP8"), el(0xe0, el(0xb0, o.width), el(0xba, o.height)))];
  if (o.opus) {
    const delay = (o.opus[10] | (o.opus[11] << 8)) / 48000;    // how much of the start to skip
    tracks.push(
      el(0xae, el(0xd7, 2), el(0x73c5, 2), el(0x83, 2), el(0x86, "A_OPUS"), el(0x63a2, o.opus), el(0x56aa, Math.round(delay * 1e9)),
        el(0x56bb, 80_000_000), el(0xe1, el(0xb5, float(48000)), el(0x9f, 2))),
    );
  }
  // A new cluster starts at every key picture, so a player can jump there.
  const clusters: Uint8Array[] = [];
  let part: Uint8Array[] = [];
  let start = 0;
  const close = () => {
    if (part.length) clusters.push(el(0x1f43b675, el(0xe7, start), ...part));
    part = [];
  };
  for (const b of [...o.blocks].sort((x, y) => x.ms - y.ms || y.track - x.track)) {
    if (!part.length || (b.track === 1 && b.key) || b.ms - start > 30000) {
      close();
      start = b.ms;
    }
    const rel = b.ms - start;
    part.push(el(0xa3, new Uint8Array([0x80 | b.track, rel >> 8, rel & 255, b.key ? 0x80 : 0]), b.data));
  }
  close();
  return concat([
    el(0x1a45dfa3, el(0x4286, 1), el(0x42f7, 1), el(0x42f2, 4), el(0x42f3, 8), el(0x4282, "webm"), el(0x4287, 4), el(0x4285, 2)),
    el(0x18538067, el(0x1549a966, el(0x2ad7b1, 1_000_000), el(0x4489, float(o.ms)), el(0x4d80, "Glowy Legion"), el(0x5741, "Glowy Legion")),
      el(0x1654ae6b, ...tracks), ...clusters),
  ]);
}
