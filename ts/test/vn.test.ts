import { test } from "node:test";
import assert from "node:assert/strict";
import { vnCheck } from "../src/vn.js";

test("họ tên, ngày sinh, số điện thoại bị hạ trần điểm", () => {
  for (const p of ["Nguyen@1995", "0912345678", "thiennga2005", "Phương0203"]) assert.equal(vnCheck(p).cap, 1, p);
});
test("chuỗi ngẫu nhiên và cụm từ dài không bị hạ", () => {
  for (const p of ["W?]t9e8wG_hD16&:", "khóa-phịch-lớn-chim-vở"]) assert.equal(vnCheck(p).cap, 4, p);
});
