import { Compass, Moon, Sun, ArrowUpRight, ShieldCheck } from "lucide-react";
import { amount, short } from "../lib/money";

export function Header({
  dark,
  toggle,
  workspace,
}: {
  dark: boolean;
  toggle: () => void;
  workspace: boolean;
}) {
  return (
    <header>
      <div className="wrap bar">
        <a className="brand" href="#/">
          <Compass size={32} strokeWidth={2.2} />
          CashCompass
        </a>
        <nav aria-label="Điều hướng chính">
          <a href="#/" aria-current={!workspace ? "page" : undefined}>
            Tổng quan
          </a>
          <a href="#/forecast" aria-current={workspace ? "page" : undefined}>
            Dự báo
          </a>
        </nav>
        <div className="actions">
          <button
            className="icon"
            aria-label={dark ? "Bật nền sáng" : "Bật nền tối"}
            onClick={toggle}
          >
            {dark ? <Sun /> : <Moon />}
          </button>
          <a className="button" href={workspace ? "#/" : "#/forecast"}>
            {workspace ? "Trang chủ" : "Mở demo"}
            <ArrowUpRight />
          </a>
        </div>
      </div>
    </header>
  );
}
export function Metric({
  label,
  value,
  tone = "",
}: {
  label: string;
  value: number;
  tone?: string;
}) {
  return (
    <div className={"metric " + tone}>
      <span>{label}</span>
      <strong title={amount(value)}>{short(value)}</strong>
    </div>
  );
}
export function Disclaimer() {
  return (
    <footer className="wrap">
      <ShieldCheck /> Dữ liệu giả lập · Chỉ dùng để tư vấn · Không phải quyết
      định tín dụng
      <small lang="en">
        Advisory Only · Synthetic Data · Not a Credit Decision
      </small>
    </footer>
  );
}
