/** Đọc và truy vấn bộ lọc Bloom định dạng PABF (docs/INTERFACES.md §1). Chạy hoàn toàn cục bộ. */
import { murmur3_32, SEED1, SEED2 } from "./murmur3.js";

export const HEADER_SIZE = 32;
const enc = new TextEncoder();

export class BloomFormatError extends Error {}

/** Đọc và kiểm tra 32 byte đầu của tệp PABF. */
export function parseBloomHeader(u8: Uint8Array): { m: number; k: number; n: number } {
  if (u8.length < HEADER_SIZE) throw new BloomFormatError("tệp quá ngắn");
  const dv = new DataView(u8.buffer, u8.byteOffset, u8.byteLength);
  if (String.fromCharCode(u8[0]!, u8[1]!, u8[2]!, u8[3]!) !== "PABF") throw new BloomFormatError("sai magic");
  if (dv.getUint8(4) !== 1) throw new BloomFormatError("phiên bản không hỗ trợ");
  const k = dv.getUint8(5);
  const m = Number(dv.getBigUint64(8, true));
  const n = Number(dv.getBigUint64(16, true));
  if (dv.getUint32(24, true) !== 1) throw new BloomFormatError("hash_id không hỗ trợ");
  if (k < 1 || k > 32 || m < 1 || m >= 2 ** 32) throw new BloomFormatError("tham số m/k không hợp lệ");
  return { m, k, n };
}

/** k vị trí bit (h1 + i·h2) mod m; mọi số trung gian < 2^53 nên dùng Number chính xác. */
export function bloomPositions(key: Uint8Array, k: number, m: number): number[] {
  const h1 = murmur3_32(key, SEED1);
  const h2 = murmur3_32(key, SEED2);
  const out: number[] = [];
  for (let i = 0; i < k; i++) out.push((h1 + i * h2) % m);
  return out;
}

export class Bloom {
  private constructor(
    readonly m: number,
    readonly k: number,
    readonly n: number,
    private readonly bits: Uint8Array,
  ) {}

  static fromBuffer(buf: ArrayBuffer | Uint8Array): Bloom {
    const u8 = buf instanceof Uint8Array ? buf : new Uint8Array(buf);
    const { m, k, n } = parseBloomHeader(u8);
    const size = Math.ceil(m / 8);
    if (u8.length !== HEADER_SIZE + size) throw new BloomFormatError("độ dài mảng bit không khớp");
    return new Bloom(m, k, n, u8.subarray(HEADER_SIZE));
  }

  positions(key: Uint8Array): number[] {
    return bloomPositions(key, this.k, this.m);
  }

  hasBytes(key: Uint8Array): boolean {
    const h1 = murmur3_32(key, SEED1);
    const h2 = murmur3_32(key, SEED2);
    for (let i = 0; i < this.k; i++) {
      const pos = (h1 + i * h2) % this.m;
      if (((this.bits[Math.floor(pos / 8)]! >> (pos & 7)) & 1) === 0) return false;
    }
    return true;
  }

  /** Mật khẩu có (có thể) nằm trong danh sách? false là chắc chắn không; true có xác suất dương tính giả ≈ fpr(). */
  has(password: string): boolean {
    return this.hasBytes(enc.encode(password));
  }

  fillRatio(): number {
    let ones = 0;
    for (let i = 0; i < this.bits.length; i++) {
      let v = this.bits[i]!;
      while (v) {
        v &= v - 1;
        ones++;
      }
    }
    return ones / this.m;
  }

  /** Xác suất dương tính giả lý thuyết (1 − e^{−kn/m})^k. */
  theoreticalFpr(): number {
    return (1 - Math.exp((-this.k * this.n) / this.m)) ** this.k;
  }

  /** Xác suất dương tính giả *đo được* từ độ lấp đầy: (số bit 1 / m)^k. */
  fprFromFill(): number {
    return this.fillRatio() ** this.k;
  }
}
