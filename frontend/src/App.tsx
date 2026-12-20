import { useEffect, useState } from "react";
import { Language } from "./lib/language";
import "./styles/workspace.css";
import "./styles/simulation.css";
import "./styles/landing.css";
import "./styles/demo.css";
import { Header, Disclaimer } from "./components/UI";
import { Portfolio } from "./features/demo/Portfolio";
import { Advice, useSampleSession } from "./features/advice/Advice";
import { Forecast } from "./features/forecast/Forecast";
import { Try } from "./features/simulation/Try";
import { Overview, PublicHeader } from "./features/landing/Public";
import { Tour } from "./features/demo/Tour";
import { CaseGallery, RoleGate } from "./features/demo/RoleGate";
import "./styles/navigation.css";

const cases = "(SME0009|SME1091|SME0007|SME1338)";
const demoStoryRoute = new RegExp(
  "^#/demo/" + cases + "(?:/(intro|result|step/([1-6])))?$",
);
const caseRoute = new RegExp(
  "^#/(owner|advice|review|forecast)(?:/" + cases + ")?(/sim|/compare)?$",
);

export default function App() {
  const [dark, setDark] = useState(
    () => localStorage.getItem("cc.theme") === "dark",
  );
  const [en, setEn] = useState(() => localStorage.getItem("cc.lang") === "en");
  const [hash, setHash] = useState(location.hash);
  const path = hash.split("?")[0];
  const session = useSampleSession();

  const isRoleGate = path === "#/demo" || path === "#/demo/";
  const isGallery = path === "#/demo/cases" || path === "#/demo/owner";
  const demoStory = demoStoryRoute.exec(path);
  const match = caseRoute.exec(path);
  const id = match?.[2] || "SME1091";
  const owner = match?.[1] === "owner";
  const portfolio = path === "#/rm";
  const staff = portfolio || (!!match && !owner);
  const trying = path === "#/try" || path === "#try";
  const stage = demoStory?.[3] || demoStory?.[2] || "intro";
  const label = en ? "Cash flow" : "Dòng tiền";
  const page = isRoleGate || isGallery || demoStory
    ? "Demo"
    : owner
      ? label
      : staff
        ? "RM"
        : trying
          ? en
            ? "Try it"
            : "Dùng thử"
          : label;

  useEffect(() => {
    const route = () => setHash(location.hash);
    window.addEventListener("hashchange", route);
    return () => window.removeEventListener("hashchange", route);
  }, []);
  useEffect(() => {
    const anchor = document.getElementById(path.slice(1));
    if (anchor && path !== "#overview") anchor.scrollIntoView();
    else window.scrollTo(0, 0);
    const main = document.querySelector<HTMLElement>("main");
    if (main && !main.contains(document.activeElement)) {
      main.tabIndex = -1;
      main.focus({ preventScroll: true });
    }
  }, [path]);
  useEffect(() => {
    const mode = dark ? "dark" : "light";
    document.documentElement.dataset.theme = mode;
    localStorage.setItem("cc.theme", mode);
  }, [dark]);
  useEffect(() => {
    document.documentElement.lang = en ? "en" : "vi";
    localStorage.setItem("cc.lang", en ? "en" : "vi");
    document.title = "CashCompass · " + page;
  }, [en, page]);

  const header = {
    dark,
    toggle: () => setDark((d) => !d),
    switchLang: () => setEn((e) => !e),
  };

  return (
    <Language.Provider value={en}>
      <button
        className="cc-skip"
        onClick={() => document.querySelector<HTMLElement>("main")?.focus()}
      >
        {en ? "Skip to content" : "Đến nội dung chính"}
      </button>
      {staff ? <Header workspace {...header} /> : <PublicHeader {...header} />}
      {portfolio ? (
        <Portfolio session={session} />
      ) : match?.[1] === "forecast" ? (
        <Forecast
          key={path}
          guided={false}
          initialId={id}
          initialMode={
            match[3] === "/compare"
              ? "/compare"
              : match[3] === "/sim"
                ? "/sim"
                : ""
          }
        />
      ) : match ? (
        <Advice
          key={path}
          id={id}
          session={session}
          owner={owner}
          reviewing={match[1] === "review"}
        />
      ) : isRoleGate ? (
        <RoleGate />
      ) : isGallery ? (
        <CaseGallery />
      ) : demoStory ? (
        <Tour
          key={demoStory[1]}
          id={demoStory[1]}
          stage={stage}
          phone={(
            tab: string,
            delay = 0,
            onDelay?: (delay: number) => void,
          ) => (
            <Advice
              key={[demoStory[1], stage, tab].join("-")}
              session={session}
              id={demoStory[1]}
              owner
              demoTab={tab}
              demoDelay={delay}
              onDelay={onDelay}
            />
          )}
        />
      ) : trying ? (
        <main className="cc-try">
          <Try />
        </main>
      ) : (
        <Overview />
      )}
      {!demoStory && !owner && <Disclaimer />}
    </Language.Provider>
  );
}
