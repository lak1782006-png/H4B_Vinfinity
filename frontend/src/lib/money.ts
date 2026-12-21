import { useContext } from "react";
import { Language } from "./language";
const vi = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 3 });
const us = new Intl.NumberFormat("en-US", { maximumFractionDigits: 3 });
export function useMoney() {
  const en = useContext(Language);
  const digits = en ? us : vi;
  const amount = (n: number) => digits.format(n) + " ₫";
  const short = (n: number) => {
    const abs = Math.abs(n);
    if (abs >= 1e9) return digits.format(n / 1e9) + (en ? " bn" : " tỷ");
    if (abs >= 1e6) return digits.format(n / 1e6) + (en ? " m" : " triệu");
    return amount(n);
  };
  return { amount, short };
}
