/** Ước lượng số đoán bằng mô hình Markov bậc 2 + bảng xếp hạng Monte Carlo (F5). Định dạng: docs/MARKOV_FORMAT.md. */
const LOG10_2 = Math.log10(2.0);

export interface RankTable {
  cost_unit_bits: number;
  n_samples: number;
  n_kept: number;
  costs: number[];
  log10_guesses: number[];
  model: { order: number; alphabet: string; A: number; end_index: number; unknown_cost: number };
}

export function guessesLog10FromTable(table: Pick<RankTable, "costs" | "log10_guesses">, cost: number): number {
  const { costs, log10_guesses: vals } = table;
  const cap = (cost * LOG10_2) / 256;
  let v: number;
  const last = costs.length - 1;
  if (cost <= costs[0]!) v = vals[0]!;
  else if (cost >= costs[last]!) v = vals[last]! + ((cost - costs[last]!) * LOG10_2) / 256;
  else {
    let lo = 0;
    let hi = last;
    while (hi - lo > 1) {
      const mid = (lo + hi) >> 1;
      if (costs[mid]! <= cost) lo = mid;
      else hi = mid;
    }
    const t = (cost - costs[lo]!) / (costs[hi]! - costs[lo]!);
    v = vals[lo]! + t * (vals[hi]! - vals[lo]!);
  }
  return Math.max(0.0, Math.min(v, cap));
}

export class MarkovEstimator {
  private readonly index = new Map<string, number>();
  private readonly A: number;
  private readonly end: number;
  private readonly unknown: number;

  constructor(
    private readonly matrix: Uint16Array,
    readonly table: RankTable,
  ) {
    if (table.model.order !== 2) throw new Error("chỉ hỗ trợ mô hình bậc 2");
    this.A = table.model.A;
    this.end = table.model.end_index;
    this.unknown = table.model.unknown_cost;
    [...table.model.alphabet].forEach((c, i) => this.index.set(c, i));
    if (matrix.length !== this.A * this.A * this.A) throw new Error("kích thước ma trận không khớp");
  }

  static fromBuffers(modelBin: ArrayBuffer, table: RankTable): MarkovEstimator {
    const dv = new DataView(modelBin);
    const m = new Uint16Array(modelBin.byteLength >> 1);
    for (let i = 0; i < m.length; i++) m[i] = dv.getUint16(i * 2, true);
    return new MarkovEstimator(m, table);
  }

  /** Tổng chi phí nguyên (đơn vị 1/256 bit) của mật khẩu; ký tự ngoài bảng chữ cái: chi phí cố định và đặt lại ngữ cảnh. */
  cost(password: string): number {
    const A = this.A;
    let c1 = this.end; // ký tự trước đó (gần nhất)
    let c2 = this.end;
    let total = 0;
    for (const ch of password) {
      const c = this.index.get(ch);
      if (c === undefined) {
        total += this.unknown;
        c1 = c2 = this.end;
        continue;
      }
      total += this.matrix[(c1 + A * c2) * A + c]!;
      c2 = c1;
      c1 = c;
    }
    return total + this.matrix[(c1 + A * c2) * A + this.end]!;
  }

  guessesLog10(password: string): number {
    return guessesLog10FromTable(this.table, this.cost(password));
  }
}
