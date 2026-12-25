/** Lời khuyên tiếng Việt cho các mã cảnh báo của audit. */
export const WARNING_TEXT: Record<string, { title: string; tip: string }> = {
  top100_password: { title: "Nằm trong 100 mật khẩu phổ biến nhất", tip: "Đổi ngay: kẻ tấn công thử những mật khẩu này đầu tiên." },
  common_password: { title: "Là một mật khẩu phổ biến", tip: "Đừng dùng nguyên một mật khẩu từng bị lộ; hãy dùng cụm từ ngẫu nhiên dài." },
  dictionary: { title: "Chứa từ trong từ điển", tip: "Ghép nhiều từ ngẫu nhiên không liên quan (cụm mật khẩu) thay vì một từ quen thuộc." },
  leet: { title: "Thay ký tự kiểu a→@, o→0 rất dễ đoán", tip: "Kẻ tấn công đã biết các phép thay này; chúng chỉ tăng độ khó rất ít." },
  keyboard: { title: "Có dãy phím liền kề trên bàn phím", tip: "Các đường đi như qwerty, 1qaz2wsx nằm trong từ điển tấn công." },
  date: { title: "Chứa ngày tháng/năm", tip: "Ngày sinh và năm hiện tại chỉ có vài nghìn khả năng; tránh dùng." },
  repeat: { title: "Có đoạn lặp lại", tip: "Lặp một đoạn không làm tăng đáng kể số lần phải đoán." },
  sequence: { title: "Có dãy tăng/giảm đều (abc, 123, 987)", tip: "Dãy liên tiếp được thử rất sớm." },
  short: { title: "Quá ngắn (dưới 8 ký tự)", tip: "Mỗi ký tự thêm vào nhân số khả năng lên hàng chục lần; hãy dài từ 12–16 ký tự." },
  digits_only: { title: "Chỉ gồm chữ số", tip: "Chỉ 10 ký tự khả dĩ mỗi vị trí; thêm chữ cái và độ dài." },
};
export const SCORE_LABEL = ["Rất yếu", "Yếu", "Trung bình", "Khá", "Mạnh"] as const;
export const PATTERN_LABEL: Record<string, string> = {
  dictionary: "từ điển", leet: "leet", keyboard: "bàn phím", date: "ngày tháng", repeat: "lặp", sequence: "dãy", bruteforce: "ngẫu nhiên",
};
