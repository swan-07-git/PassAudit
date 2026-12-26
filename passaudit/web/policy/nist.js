// Đối chiếu chính sách A với NIST SP 800-63B-4 (mục 3.1.1.2). Chỉ đọc biểu mẫu, không gửi dữ liệu.
(() => {
  const editor = document.getElementById("editor-A");
  const card = document.createElement("article");
  card.className = "card";
  card.innerHTML = '<h2>Đối chiếu NIST SP 800-63B-4 (chính sách A)</h2><label><input type="checkbox" id="nist-mfa"> Mật khẩu chỉ là một yếu tố trong xác thực đa yếu tố</label><ul id="nist-list"></ul>';
  document.getElementById("editors").after(card);
  const num = (id) => { const v = document.getElementById(id)?.value; return v ? Number(v) : null; };
  function check() {
    const need = document.getElementById("nist-mfa").checked ? 8 : 15;
    const min = num("min-A"), max = num("max-A");
    if (min === null || max === null) return;
    const rules = [...editor.querySelectorAll('input[type="checkbox"]:checked')]
      .filter((c) => c.closest("label")?.textContent.includes("bắt buộc")).length;
    const rows = [
      [min >= need, `Độ dài tối thiểu ${min} (yêu cầu ít nhất ${need}).`],
      [max >= 64, `Độ dài tối đa ${max} (nên cho phép ít nhất 64).`],
      [rules === 0, rules ? `Đang bắt buộc ${rules} loại ký tự: NIST không cho phép quy tắc thành phần.` : "Không ép loại ký tự."],
      [num("run-A") === null, num("run-A") === null ? "Không giới hạn ký tự lặp." : "Giới hạn ký tự lặp cũng là quy tắc thành phần, nên bỏ."],
    ];
    const items = rows.map(([ok, text]) => `<li>${ok ? "✅" : "⚠️"} ${text}</li>`);
    items.push("<li>ℹ️ Máy chủ còn phải chặn mật khẩu phổ biến, đã lộ; không bắt đổi định kỳ.</li>");
    document.getElementById("nist-list").innerHTML = items.join("");
  }
  for (const ev of ["input", "change", "click"]) document.addEventListener(ev, () => setTimeout(check));
  setTimeout(check, 500);
})();
