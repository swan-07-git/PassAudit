/** MurmurHash3 x86 32-bit (Appleby), tự cài đặt. Khoá là byte; kết quả là số nguyên không dấu 32 bit. */
export const SEED1 = 0;
export const SEED2 = 0x9747b28c;

export function murmur3_32(key: Uint8Array, seed: number): number {
  const c1 = 0xcc9e2d51;
  const c2 = 0x1b873593;
  let h = seed >>> 0;
  const nblocks = key.length >>> 2;
  for (let b = 0; b < nblocks; b++) {
    const o = b << 2;
    let k = (key[o]! | (key[o + 1]! << 8) | (key[o + 2]! << 16) | (key[o + 3]! << 24)) >>> 0;
    k = Math.imul(k, c1);
    k = ((k << 15) | (k >>> 17)) >>> 0;
    k = Math.imul(k, c2);
    h = (h ^ k) >>> 0;
    h = ((h << 13) | (h >>> 19)) >>> 0;
    h = (Math.imul(h, 5) + 0xe6546b64) >>> 0;
  }
  const tail = nblocks << 2;
  const rem = key.length & 3;
  if (rem) {
    let k1 = 0;
    if (rem === 3) k1 ^= key[tail + 2]! << 16;
    if (rem >= 2) k1 ^= key[tail + 1]! << 8;
    k1 ^= key[tail]!;
    k1 = Math.imul(k1 >>> 0, c1);
    k1 = ((k1 << 15) | (k1 >>> 17)) >>> 0;
    k1 = Math.imul(k1, c2);
    h = (h ^ k1) >>> 0;
  }
  h = (h ^ key.length) >>> 0;
  h ^= h >>> 16;
  h = Math.imul(h, 0x85ebca6b) >>> 0;
  h ^= h >>> 13;
  h = Math.imul(h, 0xc2b2ae35) >>> 0;
  h ^= h >>> 16;
  return h >>> 0;
}
