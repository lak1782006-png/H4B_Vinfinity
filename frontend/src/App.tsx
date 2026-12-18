import { Portfolio } from "./features/demo/Portfolio";
import "./styles/workspace.css";
import { Advice, useSampleSession } from "./features/advice/Advice";
import { Demo } from "./features/demo/Demo";
import "./styles/demo.css";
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
  const advice = /^#\/advice\/(SME0009|SME1091|SME0007|SME1338)$/.exec(hash);
  const owner = /^#\/owner(?:\/(SME0009|SME1091|SME0007|SME1338))?$/.exec(hash);
  const session = useSampleSession();
  const portfolio = hash === "#/rm";
  const demo = hash === "#/demo";
  const tour = /^#\/demo\/(SME0009|SME1091|SME0007|SME1338)$/.exec(hash);
  const match =
    tour ??
    /^#\/forecast(?:\/(SME0009|SME1091|SME0007|SME1338))?(\/sim|\/compare)?$/.exec(
      hash,
    );
  useEffect(() => {
    const route = () => setHash(location.hash);
    window.addEventListener("hashchange", route);
    return () => window.removeEventListener("hashchange", route);
  }, []);
  useEffect(() => {
    const el = document.getElementById(
      hash === "#/try" ? "try" : hash.slice(1),
    );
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
        workspace={portfolio || !!owner || !!advice || demo || !!match}
        dark={dark}
        toggle={() => setDark(!dark)}
        switchLang={() => setEn(!en)}
      />
      {portfolio ? (
        <Portfolio session={session} />
      ) : advice || owner ? (
        <Advice
          session={session}
          owner={!!owner}
          id={advice?.[1] || owner?.[1] || "SME1091"}
        />
      ) : demo ? (
        <Demo />
      ) : match ? (
        <Forecast
          key={hash}
          guided={!!tour}
          initialMode={
            match[2] === "/compare" ? "/compare" : match[2] ? "/sim" : ""
          }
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
