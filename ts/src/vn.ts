// Lớp cảnh báo thói quen đặt mật khẩu của người Việt. Không đổi bộ chấm F3 (audit.ts), chỉ hạ trần điểm.
const NAMES = ("nguyen tran pham hoang huynh phan dang bui ngo duong dinh trinh truong " +
  "thien anh linh trang huong thao phuong ngoc hang thuy hanh yen nhung quynh huyen dung tuan minh duc " +
  "hung thanh trung quang long nam khanh hieu dat son tung khoa phong quan hai nga mai lan hoa").split(" ");

export interface VnFinding { kinds: string[]; cap: number }

const fold = (s: string): string => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase()
  .replace(/@/g, "a").replace(/\$/g, "s");

export function vnCheck(password: string): VnFinding {
  const s = fold(password);
  if (/^(\+?84|0)[35789]\d{8}$/.test(s.replace(/[\s.-]/g, ""))) return { kinds: ["số điện thoại Việt Nam"], cap: 1 };
  const kinds: string[] = [];
  let rest = s;
  for (const n of [...NAMES].sort((a, b) => b.length - a.length)) if (rest.includes(n)) rest = rest.split(n).join(" ");
  const hasName = rest !== s;
  const date = /(19[5-9]\d|20[0-2]\d)|(0[1-9]|[12]\d|3[01])(0[1-9]|1[0-2])(\d\d)?/.test(s);
  if (/(\+?84|0)[35789]\d{8}/.test(s)) kinds.push("số điện thoại");
  // chỉ coi là họ tên khi phần còn lại gần như không có chữ cái nào khác
  const nameBased = hasName && rest.replace(/[^a-z]/g, "").length <= 2;
  if (nameBased) kinds.push("họ tên người Việt");
  if (nameBased && date) kinds.push("năm hoặc ngày sinh");
  return { kinds, cap: kinds.length ? 1 : 4 };
}
