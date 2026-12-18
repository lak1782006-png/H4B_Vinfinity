const digits = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 3 });
export const amount = (n: number) => digits.format(n) + " ₫";
export function short(n: number) {
  const abs = Math.abs(n);
  if (abs >= 1e9) return digits.format(n / 1e9) + " tỷ";
  if (abs >= 1e6) return digits.format(n / 1e6) + " triệu";
  return amount(n);
}
