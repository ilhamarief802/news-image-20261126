/**
 * The Day in Review — 26 November 2026
 *
 * make.fun entry for "Sum up 26 November's world news in one image".
 * Copies the finished poster to /output/entry.png, checking the gate's rules
 * first so an invalid file can never be handed to the judge.
 *
 * Node 22, standard library only, no network.
 */

import { copyFileSync, readFileSync, statSync, mkdirSync } from 'node:fs';
import { join } from 'node:path';

const MAX_BYTES = 1024 * 1024;
const MAX_SIDE = 1024;

function die(msg: string): never {
  console.error('entry: ' + msg);
  process.exit(1);
}

/** Read width/height from the PNG IHDR chunk. */
function pngSize(buf: Buffer): { w: number; h: number } {
  if (buf.length < 24) die('file is too short to be a PNG');
  if (buf.readUInt32BE(0) !== 0x89504e47) die('file does not start with the PNG signature');
  return { w: buf.readUInt32BE(16), h: buf.readUInt32BE(20) };
}

const src = new URL('./assets/entry.png', import.meta.url);
const outDir = process.env.MAKEFUN_OUTPUT_DIR ?? '/output';
const dest = join(outDir, 'entry.png');

/** A whole PNG: signature, IHDR first, and a terminating IEND chunk. */
function assertWholePng(buf: Buffer): void {
  if (buf.readUInt32BE(0) !== 0x89504e47 || buf.readUInt32BE(4) !== 0x0d0a1a0a) {
    die('file does not start with the PNG signature');
  }
  const iend = Buffer.from([0x49, 0x45, 0x4e, 0x44, 0xae, 0x42, 0x60, 0x82]);
  if (buf.subarray(-8).compare(iend) !== 0) die('PNG does not end with IEND: truncated');
}

const bytes = statSync(src).size;
if (bytes > MAX_BYTES) die(`image is ${bytes} bytes, over the ${MAX_BYTES} limit`);

const buf = readFileSync(src);
assertWholePng(buf);
const { w, h } = pngSize(buf);
if (w > MAX_SIDE || h > MAX_SIDE) die(`image is ${w}x${h}, over ${MAX_SIDE}x${MAX_SIDE}`);

mkdirSync(outDir, { recursive: true });
copyFileSync(src, dest);

console.log(`entry.png ${w}x${h} ${bytes} bytes -> ${dest}`);
