import {
  Compass,
  Moon,
  Sun,
  ArrowUpRight,
  ShieldCheck,
  Menu,
  X,
  ArrowUp,
} from "lucide-react";
import { useState, useRef } from "react";
import { useMoney } from "../lib/money";
import { useCopy } from "../lib/language";

export function Header({
  dark,
  toggle,
  workspace,
  switchLang,
}: {
  dark: boolean;
  toggle: () => void;
  workspace: boolean;
  switchLang: () => void;
}) {
  const t = useCopy();
  const [open, expand] = useState(false);
  const trigger = useRef<HTMLButtonElement>(null);
  return (
    <header
      onKeyDown={(e) => {
        if (e.key === "Escape") {
          expand(false);
          trigger.current?.focus();
        }
      }}
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget)) expand(false);
      }}
    >
      <div className="wrap bar">
        <a className="brand" href="#overview" onClick={() => expand(false)}>
          <Compass />
          CashCompass
        </a>
        <nav
          id="links"
          className={open ? "expanded" : ""}
          onClick={() => expand(false)}
          aria-label={t("Điều hướng chính", "Main navigation")}
        >
          <a href="#/rm">{t("Danh mục RM", "RM portfolio")}</a>
          <a href="#/live">Live API</a>
          {workspace ? (
            <>
              <a href="#/demo">{t("Bốn tình huống", "Case tour")}</a>
              <a href="#/try">{t("Tự thử", "Try it")}</a>
              <a href="#process">{t("Cách hoạt động", "How it works")}</a>
            </>
          ) : (
            <>
              <a href="#stories">{t("Tình huống", "Cases")}</a>
              <a href="#process">{t("Cách hoạt động", "How it works")}</a>
              <a href="#trust">{t("Quyền riêng tư", "Privacy")}</a>
            </>
          )}
        </nav>
        <div className="actions">
          <button
            className="icon lang"
            aria-label={t("EN · Switch to English", "VI · Chuyển sang tiếng Việt")}
            onClick={switchLang}
          >
            {t("EN", "VI")}
          </button>
          <button
            className="icon"
            aria-label={
              dark
                ? t("Bật nền sáng", "Light mode")
                : t("Bật nền tối", "Dark mode")
            }
            onClick={toggle}
          >
            {dark ? <Sun /> : <Moon />}
          </button>
          <a
            className="button"
            onClick={() => expand(false)}
            href={workspace ? "#overview" : "#/demo"}
          >
            {workspace ? t("Trang chủ", "Home") : t("Mở demo", "Demo")}
            <ArrowUpRight />
          </a>
          <button
            ref={trigger}
            className="icon menu"
            aria-controls="links"
            aria-expanded={open}
            aria-label="Menu"
            onClick={() => expand(!open)}
          >
            {open ? <X /> : <Menu />}
          </button>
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
  const { short, amount } = useMoney();
  return (
    <div className={"metric " + tone}>
      <span>{label}</span>
      <strong title={amount(value)}>{short(value)}</strong>
    </div>
  );
}
export function Disclaimer() {
  const t = useCopy();
  return (
    <footer className="wrap">
      <div className="row">
        <a href="#overview" className="brand">
          <Compass />
          CashCompass
        </a>
        <a href="#stories">{t("Bốn tình huống", "Four cases")}</a>
        <a href="#/try">{t("Dùng thử", "Try it")}</a>
        <button
          className="icon"
          aria-label={t("Về đầu trang", "Back to top")}
          onClick={() => window.scrollTo(0, 0)}
        >
          <ArrowUp />
        </button>
      </div>
      <div className="row">
        <b>VINfinity · Hack4Biz</b>
        <span>
          <ShieldCheck />{" "}
          {t(
            "Dữ liệu giả lập · Chỉ dùng để tư vấn · Không phải quyết định tín dụng",
            "Advisory Only · Synthetic Data · Not a Credit Decision",
          )}
        </span>
      </div>
    </footer>
  );
}
