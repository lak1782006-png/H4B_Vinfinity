import { useState, useEffect } from "react";
import { Header, Disclaimer } from "./components/UI";
import { Try } from "./features/simulation/Try";
import "./styles/simulation.css";
import { Hero } from "./features/landing/Hero";
import { Journey } from "./features/landing/Journey";
import { Forecast } from "./features/forecast/Forecast";
import { Language } from "./lib/language";
import "./styles/landing.css";

export default function App() {
  const [dark, setDark] = useState(
    () => localStorage.getItem("cc.theme") === "dark",
  );
  const [en, setEn] = useState(() => localStorage.getItem("cc.lang") === "en");
  const [hash, setHash] = useState(location.hash);
  const match =
    /^#\/forecast(?:\/(SME0009|SME1091|SME0007|SME1338))?(\/sim)?$/.exec(hash);
  useEffect(() => {
    const route = () => setHash(location.hash);
    window.addEventListener("hashchange", route);
    return () => window.removeEventListener("hashchange", route);
  }, []);
  useEffect(() => {
    const el = document.getElementById(hash.slice(1));
    if (el) el.scrollIntoView();
    else window.scrollTo(0, 0);
  }, [hash]);
  useEffect(() => {
    const mode = dark ? "dark" : "light";
    document.documentElement.dataset.theme = mode;
    localStorage.setItem("cc.theme", mode);
  }, [dark]);
  useEffect(() => {
    document.documentElement.lang = en ? "en" : "vi";
    localStorage.setItem("cc.lang", en ? "en" : "vi");
    document.title = en
      ? "CashCompass · Cash flow forecast"
      : "CashCompass · Dự báo dòng tiền";
  }, [en]);
  return (
    <Language.Provider value={en}>
      <Header
        workspace={!!match}
        dark={dark}
        toggle={() => setDark(!dark)}
        switchLang={() => setEn(!en)}
      />
      {match ? (
        <Forecast
          key={hash}
          startSim={!!match[2]}
          initialId={match[1] || "SME1091"}
        />
      ) : (
        <main>
          <Hero />
          <Try />
          <Journey />
        </main>
      )}
      <Disclaimer />
    </Language.Provider>
  );
}
