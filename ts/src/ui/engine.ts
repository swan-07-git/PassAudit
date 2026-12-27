/** Lõi chấm điểm không phụ thuộc DOM (dùng trong trang web, popup và service worker). */
import { analyze, scoreOf, type AuditData, type AuditResult } from "../audit.js";
import type { MarkovEstimator } from "../markov.js";

export const MAX_LEN = 256;

export interface Verdict {
  result: AuditResult;
  markovLog10: number | null;
  theoryLog10: number;
  finalLog10: number;
  score: number;
  leaked: boolean | null;
  truncated: boolean;
}

export class AnalysisEngine {
  /** Bộ lọc mật khẩu đã lộ: Bloom đầy đủ (trang web) hoặc RangeBloom (tiện ích). */
  bloom: { has(password: string): boolean } | null = null;
  constructor(readonly data: AuditData, readonly markov: MarkovEstimator | null) {}

  /** Phần mật khẩu thực sự được chấm (cắt ở MAX_LEN ký tự). */
  static clip(password: string): string {
    const chars = Array.from(password);
    return chars.length > MAX_LEN ? chars.slice(0, MAX_LEN).join("") : password;
  }

  run(password: string): Verdict {
    const pw = AnalysisEngine.clip(password);
    const truncated = pw !== password;
    const result = analyze(pw, this.data);
    const markovLog10 = this.markov && pw ? this.markov.guessesLog10(pw) : null;
    // entropy lý thuyết nếu mật khẩu được chọn đều trên các lớp ký tự đã dùng: ℓ·log2|Σ| bit
    const theoryLog10 = pw ? result.length * Math.log10(result.cardinality) : 0;
    const finalLog10 = pw ? Math.min(result.guessesLog10, markovLog10 ?? Infinity) : 0;
    const leaked = this.bloom && pw ? this.bloom.has(pw) : null;
    const score = !pw || leaked ? 0 : scoreOf(finalLog10);
    return { result, markovLog10, theoryLog10, finalLog10, score, leaked, truncated };
  }
}

