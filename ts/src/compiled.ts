/** Nạp từ điển + ô-tô-mát Aho–Corasick dựng sẵn (audit_dict.bin, định dạng: passaudit/audit/compiled.py). */
import { cpLen, foldChar, type Match, type Matcher } from "./aho.js";
import type { AuditData, Dict } from "./audit.js";

/** Cùng thuật toán khớp với AhoCorasick, chạy trên bảng phẳng thay vì dựng lại trie. */
export class CompiledAhoCorasick implements Matcher {
  constructor(
    private readonly patterns: string[],
    private readonly edgeStart: Int32Array,
    private readonly edgeChar: Int32Array,
    private readonly edgeTarget: Int32Array,
    private readonly fail: Int32Array,
    private readonly dictLink: Int32Array,
    private readonly endStart: Int32Array,
    private readonly endIndex: Int32Array,
  ) {}

  /** goto(node, cp) bằng tìm kiếm nhị phân trên các cung của nút; -1 nếu không có. */
  private next(node: number, cp: number): number {
    let lo = this.edgeStart[node]!;
    let hi = this.edgeStart[node + 1]! - 1;
    while (lo <= hi) {
      const mid = (lo + hi) >> 1;
      const c = this.edgeChar[mid]!;
      if (c === cp) return this.edgeTarget[mid]!;
      if (c < cp) lo = mid + 1;
      else hi = mid - 1;
    }
    return -1;
  }

  findAll(text: readonly string[]): Match[] {
    const out: Match[] = [];
    let s = 0;
    for (let pos = 0; pos < text.length; pos++) {
      const cp = foldChar(text[pos]!).codePointAt(0)!;
      let t = this.next(s, cp);
      while (t < 0 && s !== 0) {
        s = this.fail[s]!;
        t = this.next(s, cp);
      }
      s = t < 0 ? 0 : t;
      for (let u = this.endStart[s + 1]! > this.endStart[s]! ? s : this.dictLink[s]!; u !== 0; u = this.dictLink[u]!) {
        for (let e = this.endStart[u]!; e < this.endStart[u + 1]!; e++) {
          const index = this.endIndex[e]!;
          const pattern = this.patterns[index]!;
          out.push({ start: pos + 1 - cpLen(pattern), endExclusive: pos + 1, pattern, index });
        }
      }
    }
    return out;
  }
}

interface Meta {
  name: string;
  words: string;
  ranks: number[];
  nodes: number;
  edges: number;
  ends: number;
}

/** Giải mã tệp PADC. Int32Array đọc theo thứ tự byte của máy; mọi trình duyệt chạy trên máy little-endian. */
export function decodeAuditData(buf: ArrayBuffer): AuditData {
  const u8 = new Uint8Array(buf);
  if (String.fromCharCode(...u8.subarray(0, 4)) !== "PADC" || u8[4] !== 1) throw new Error("audit_dict.bin: sai định dạng");
  const headLen = new DataView(buf).getUint32(8, true);
  const head = JSON.parse(new TextDecoder().decode(u8.subarray(12, 12 + headLen))) as { dictionaries: Meta[] };
  let off = 12 + headLen;
  const take = (n: number): Int32Array => {
    const a = new Int32Array(buf, off, n);
    off += 4 * n;
    return a;
  };
  const dictionaries: Dict[] = head.dictionaries.map((m) => {
    const words = m.words.split("\n");
    const rank = new Map<string, number>();
    for (let i = 0; i < words.length; i++) rank.set(words[i]!, m.ranks[i]!);
    // thứ tự lấy mảng phải đúng như bên ghi
    const ac = new CompiledAhoCorasick(words, take(m.nodes + 1), take(m.edges), take(m.edges), take(m.nodes), take(m.nodes), take(m.nodes + 1), take(m.ends));
    return { name: m.name, ac, rank };
  });
  if (off !== buf.byteLength) throw new Error("audit_dict.bin: độ dài không khớp");
  return { dictionaries };
}
