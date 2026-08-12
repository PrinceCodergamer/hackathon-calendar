/**
 * Dependency-free PWA icon generator.
 *
 * Renders the favicon motif (lavender rounded square + white calendar sheet +
 * the three deadline pips) to real RGBA PNGs using only Node built-ins
 * (zlib for deflate, manual PNG chunk/CRC encoding). No sharp, no canvas.
 *
 *   node scripts/gen-icons.mjs   →  writes public/pwa-192.png & pwa-512.png
 *
 * Geometry is computed in supersampled pixel space with SDFs; every edge uses
 * an analytical coverage ramp (1px feather) so corners anti-alias cleanly.
 */
import { deflateSync } from 'node:zlib';
import { writeFileSync, mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const root = join(dirname(fileURLToPath(import.meta.url)), '..', 'public');
mkdirSync(root, { recursive: true });

// ---------------------------------------------------------------------------
// SDF helpers — distances in PIXELS, positive outside the shape.
// ---------------------------------------------------------------------------
const clamp01 = (x) => (x < 0 ? 0 : x > 1 ? 1 : x);

/** coverage from a signed distance: 1 well inside, 0 well outside, ramp over `f` px */
const cov = (d, f = 1) => clamp01(0.5 - d / f);

/** rounded-rect SDF (rectangle centred on 0,0, half-extents hw/hh, corner r) */
function sdRoundRect(px, py, hw, hh, r) {
  const qx = Math.abs(px) - (hw - r);
  const qy = Math.abs(py) - (hh - r);
  const ax = Math.max(qx, 0);
  const ay = Math.max(qy, 0);
  const outside = Math.hypot(ax, ay);
  const inside = Math.min(Math.max(qx, qy), 0);
  return outside + inside - r;
}

/** plain rect SDF */
const sdRect = (px, py, hw, hh) => Math.max(Math.abs(px) - hw, Math.abs(py) - hh);

const lerp = (a, b, t) => a + (b - a) * t;

/** src-over composite of an RGBA sample onto the accumulators */
function over(acc, r, g, b, a) {
  const na = a + acc.a * (1 - a);
  if (na <= 0) return;
  acc.r = (r * a + acc.r * acc.a * (1 - a)) / na;
  acc.g = (g * a + acc.g * acc.a * (1 - a)) / na;
  acc.b = (b * a + acc.b * acc.a * (1 - a)) / na;
  acc.a = na;
}

/**
 * Render one pixel at supersampled coordinates (x, y), canvas size S (pixels).
 * All geometry is derived from S so it scales to any icon size.
 */
function pixel(x, y, S) {
  const cx = S / 2;
  const cy = S / 2;
  const acc = { r: 0, g: 0, b: 0, a: 0 };
  const f = 1; // 1px AA feather

  // --- lavender rounded-square background ---------------------------------
  const hw = S * 0.43, hh = S * 0.43, rr = S * 0.19;
  const bgA = cov(sdRoundRect(x - cx, y - cy, hw, hh, rr), f);
  if (bgA <= 0) return acc;
  const g = clamp01((y - cy + hh) / (2 * hh)); // vertical gradient
  const bgR = lerp(0x6b, 0x4f, g), bgG = lerp(0x76, 0x57, g), bgB = lerp(0xe0, 0xc6, g);
  over(acc, bgR, bgG, bgB, bgA);

  // --- white calendar sheet ------------------------------------------------
  const sR = S * 0.055;
  const sA = cov(sdRoundRect(x - cx, y - cy, S * 0.30, S * 0.24, sR), f) * bgA;
  over(acc, 0xff, 0xff, 0xff, sA);

  // --- header band (top of sheet) -------------------------------------------
  // band: y in [cy - 0.24S, cy - 0.06S]; re-clip to sheet's rounded corners via sA
  const bandA = sA * cov(sdRect(x - cx, y - cy, S * 0.30, S * 0.18), f);
  over(acc, 0xea, 0xe7, 0xff, bandA);

  // --- binding rings ----------------------------------------------------------
  for (const dx of [-0.21, 0.21]) {
    const d = Math.hypot(x - (cx + dx * S), y - (cy - S * 0.20));
    const ringA = cov(d - S * 0.028, f) * bgA;
    over(acc, 0xff, 0xff, 0xff, ringA);
  }

  // --- deadline pips ------------------------------------------------------------
  const pipDefs = [
    [-0.175, 0.06, 0xff, 0x5d, 0x5d], // reg (red)
    [0.0, 0.06, 0x3b, 0x82, 0xf6],    // sub (blue)
    [0.175, 0.06, 0x22, 0xc5, 0x5e],  // start (green)
    [-0.09, 0.175, 0xc7, 0xc9, 0xd4], // grey
    [0.09, 0.175, 0xc7, 0xc9, 0xd4],  // grey
  ];
  for (const [dx, dy, pr, pg, pb] of pipDefs) {
    const d = Math.hypot(x - (cx + dx * S), y - (cy + dy * S));
    const pA = cov(d - S * 0.028, f) * sA;
    over(acc, pr, pg, pb, pA);
  }

  return acc;
}

// ---------------------------------------------------------------------------
// PNG encoder — 8-bit RGBA, manual chunks + zlib IDAT.
// ---------------------------------------------------------------------------
const CRC_TABLE = (() => {
  const t = new Int32Array(256);
  for (let n = 0; n < 256; n++) {
    let c = n;
    for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    t[n] = c;
  }
  return t;
})();

function crc32(buf) {
  let crc = -1;
  for (let i = 0; i < buf.length; i++) crc = (crc >>> 8) ^ CRC_TABLE[(crc ^ buf[i]) & 0xff];
  return (crc ^ -1) >>> 0;
}

function chunk(type, data) {
  const len = Buffer.alloc(4);
  len.writeUInt32BE(data.length);
  const t = Buffer.from(type, 'ascii');
  const crc = Buffer.alloc(4);
  crc.writeUInt32BE(crc32(Buffer.concat([t, data])));
  return Buffer.concat([len, t, data, crc]);
}

function encodePNG(size, rgba) {
  const sig = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(size, 0);
  ihdr.writeUInt32BE(size, 4);
  ihdr[8] = 8; // bit depth
  ihdr[9] = 6; // colour type: RGBA
  const stride = size * 4;
  const raw = Buffer.alloc((stride + 1) * size);
  for (let y = 0; y < size; y++) {
    raw[y * (stride + 1)] = 0; // filter: none
    rgba.copy(raw, y * (stride + 1) + 1, y * stride, (y + 1) * stride);
  }
  return Buffer.concat([
    sig,
    chunk('IHDR', ihdr),
    chunk('IDAT', deflateSync(raw, { level: 9 })),
    chunk('IEND', Buffer.alloc(0)),
  ]);
}

function render(size) {
  const S = size * 2; // 2× supersample for clean AA
  const rgba = Buffer.alloc(S * S * 4);
  let o = 0;
  for (let y = 0; y < S; y++) {
    for (let x = 0; x < S; x++) {
      const c = pixel(x, y, S);
      rgba[o++] = c.r;
      rgba[o++] = c.g;
      rgba[o++] = c.b;
      rgba[o++] = c.a;
    }
  }
  // box-downsample 2× → final size (premultiplied-average)
  const out = Buffer.alloc(size * size * 4);
  const F = 2;
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      let r = 0, g = 0, b = 0, a = 0;
      for (let dy = 0; dy < F; dy++) {
        for (let dx = 0; dx < F; dx++) {
          const i = ((y * F + dy) * S + (x * F + dx)) * 4;
          const a_ = rgba[i + 3];
          r += rgba[i] * a_;
          g += rgba[i + 1] * a_;
          b += rgba[i + 2] * a_;
          a += a_;
        }
      }
      const oi = (y * size + x) * 4;
      if (a > 0) {
        out[oi] = Math.round(r / a);
        out[oi + 1] = Math.round(g / a);
        out[oi + 2] = Math.round(b / a);
        out[oi + 3] = Math.round(a / (F * F));
      }
    }
  }
  return encodePNG(size, out);
}

for (const size of [192, 512]) {
  const png = render(size);
  const file = join(root, `pwa-${size}.png`);
  writeFileSync(file, png);
  console.log(`wrote ${file} (${png.length} bytes)`);
}
console.log('done');
