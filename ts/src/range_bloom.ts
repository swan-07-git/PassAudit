/**
 * Bộ lọc Bloom đọc theo đoạn: chỉ lấy k byte mà một mật khẩu cần, không nạp cả 20 MB.
 *
 * CHỈ dùng cho tệp nằm trong gói tiện ích (chrome-extension://). Vị trí các byte được đọc suy ra từ hàm băm của mật
 * khẩu, nên nếu đọc như vậy từ một máy chủ web thì máy chủ sẽ biết thông tin về mật khẩu. Hàm open() từ chối mọi URL khác.
 */
import { Bloom, HEADER_SIZE, bloomPositions, parseBloomHeader } from "./bloom.js";

type Fetch = (url: string, init?: RequestInit) => Promise<Response>;
const enc = new TextEncoder();

export class RangeBloom {
  private readonly cache = new Map<number, number>();

  private constructor(
    private readonly url: string,
    readonly m: number,
    readonly k: number,
    private readonly fetchFn: Fetch,
    private full: Bloom | null,
  ) {}

  private static async read(fetchFn: Fetch, url: string, from: number, to: number): Promise<Uint8Array> {
    const r = await fetchFn(url, { headers: { Range: `bytes=${from}-${to}` } });
    if (!r.ok) throw new Error(`bloom.bin: HTTP ${r.status}`);
    return new Uint8Array(await r.arrayBuffer());
  }

  static async open(url: string, fetchFn: Fetch = (u, i) => fetch(u, i)): Promise<RangeBloom> {
    if (!url.startsWith("chrome-extension://")) throw new Error("RangeBloom chỉ dùng cho tệp trong gói tiện ích");
    const first = await RangeBloom.read(fetchFn, url, 0, HEADER_SIZE - 1);
    // Trình duyệt bỏ qua Range và trả cả tệp ⇒ dùng luôn bộ lọc đầy đủ (chậm hơn nhưng vẫn đúng)
    if (first.length > HEADER_SIZE) {
      const full = Bloom.fromBuffer(first);
      return new RangeBloom(url, full.m, full.k, fetchFn, full);
    }
    const { m, k } = parseBloomHeader(first);
    return new RangeBloom(url, m, k, fetchFn, null);
  }

  /** Đọc trước các byte cần cho ``password``; gọi và chờ xong rồi mới gọi has(). */
  async prepare(password: string): Promise<void> {
    if (this.full) return;
    const need = bloomPositions(enc.encode(password), this.k, this.m).map((p) => Math.floor(p / 8)).filter((b) => !this.cache.has(b));
    await Promise.all(need.map(async (b) => {
      const got = await RangeBloom.read(this.fetchFn, this.url, HEADER_SIZE + b, HEADER_SIZE + b);
      if (got.length !== 1) throw new Error("bloom.bin: đọc theo đoạn trả về sai độ dài");
      this.cache.set(b, got[0]!);
    }));
  }

  has(password: string): boolean {
    if (this.full) return this.full.has(password);
    return bloomPositions(enc.encode(password), this.k, this.m).every((pos) => {
      const byte = this.cache.get(Math.floor(pos / 8));
      if (byte === undefined) throw new Error("chưa gọi prepare() cho mật khẩu này");
      return ((byte >> (pos & 7)) & 1) === 1;
    });
  }
}
