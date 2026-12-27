/** Aho–Corasick trên code point (bản TypeScript của passaudit/automata/aho_corasick.py, chỉ phần find_all). */

export function foldChar(ch: string): string {
  const low = ch.toLowerCase();
  return cpLen(low) === 1 ? low : ch;
}
export function foldText(s: string): string {
  let out = "";
  for (const c of s) out += foldChar(c);
  return out;
}
export function cpLen(s: string): number {
  let n = 0;
  for (const _ of s) n++;
  return n;
}

export interface Match {
  start: number;
  endExclusive: number;
  pattern: string;
  index: number;
}

/** Phần giao diện mà bộ chấm cần (bản dựng tại chỗ và bản dựng sẵn đều đáp ứng). */
export interface Matcher {
  findAll(text: readonly string[]): Match[];
}

export class AhoCorasick implements Matcher {
  private readonly goto: Map<string, number>[] = [new Map()];
  private readonly fail: number[] = [0];
  private readonly ending: number[][] = [[]];
  private readonly dictLink: number[] = [0];

  constructor(
    private readonly patterns: string[],
    private readonly casefold = false,
  ) {
    patterns.forEach((p, idx) => {
      if (p === "") return;
      let node = 0;
      for (const ch of casefold ? foldText(p) : p) {
        let nxt = this.goto[node]!.get(ch);
        if (nxt === undefined) {
          nxt = this.goto.length;
          this.goto.push(new Map());
          this.fail.push(0);
          this.ending.push([]);
          this.dictLink.push(0);
          this.goto[node]!.set(ch, nxt);
        }
        node = nxt;
      }
      this.ending[node]!.push(idx);
    });
    const queue: number[] = [];
    for (const child of this.goto[0]!.values()) queue.push(child);
    for (let qi = 0; qi < queue.length; qi++) {
      const u = queue[qi]!;
      for (const [ch, v] of this.goto[u]!) {
        let f = this.fail[u]!;
        while (f !== 0 && !this.goto[f]!.has(ch)) f = this.fail[f]!;
        const t = this.goto[f]!.get(ch);
        this.fail[v] = t !== undefined && t !== v ? t : 0;
        queue.push(v);
      }
      const f = this.fail[u]!;
      this.dictLink[u] = this.ending[f]!.length ? f : this.dictLink[f]!;
    }
  }

  /** Mọi lần xuất hiện (kể cả chồng lấn/lồng nhau) của mọi mẫu trong dãy code point `text`. */
  findAll(text: readonly string[]): Match[] {
    const out: Match[] = [];
    let s = 0;
    for (let pos = 0; pos < text.length; pos++) {
      const ch = this.casefold ? foldChar(text[pos]!) : text[pos]!;
      while (s !== 0 && !this.goto[s]!.has(ch)) s = this.fail[s]!;
      s = this.goto[s]!.get(ch) ?? 0;
      for (let u = this.ending[s]!.length ? s : this.dictLink[s]!; u !== 0; u = this.dictLink[u]!) {
        for (const idx of this.ending[u]!) {
          const p = this.patterns[idx]!;
          out.push({ start: pos + 1 - cpLen(p), endExclusive: pos + 1, pattern: p, index: idx });
        }
      }
    }
    return out;
  }
}
