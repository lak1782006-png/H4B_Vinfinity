import { lazy, Suspense, useEffect, useState } from "react";
import { Language } from "./lib/language";
import "./styles/workspace.css";
import "./styles/simulation.css";
import "./styles/landing.css";
import "./styles/demo.css";
import { Header, Disclaimer } from "./components/UI";
import { Portfolio } from "./features/demo/Portfolio";
import { Advice, type useSampleSession } from "./features/advice/Advice";
import { Forecast } from "./features/forecast/Forecast";
import { Try } from "./features/simulation/Try";
import { Overview, PublicHeader } from "./features/landing/Public";
import { Tour } from "./features/demo/Tour";
import { CaseGallery, RoleGate } from "./features/demo/RoleGate";
import { Owner } from "./features/owner/Owner";
import {
  SME_CASE_IDS,
  useDemoSessions,
  type SmeCaseId,
} from "./features/demo/sessions";
import { readVerifiedSmeAdvice } from "./features/demo/verifiedAdvice";
import "./styles/navigation.css";

const LiveApp = lazy(() => import("./LiveApp"));

const casesPattern = "(SME0009|SME1091|SME0007|SME1338)";
const demoStoryRoute = new RegExp(
  "^#/demo/" + casesPattern + "(?:/(intro|result|step/([1-6])))?$",
);
const caseRoute = new RegExp(
  "^#/(linked/)?(owner|advice|review|forecast)(?:/" + casesPattern + ")?(/sim|/compare)?$",
);
const invalidCaseRoute = /^#\/(linked\/)?(demo|owner|advice|review|forecast)\/[^/?]+/;

export default function App() {
  const [dark, setDark] = useState(
    () => localStorage.getItem("cc.theme") === "dark",
  );
  const [en, setEn] = useState(() => localStorage.getItem("cc.lang") === "en");
  const [hash, setHash] = useState(location.hash);
  const [notice, setNotice] = useState<string | undefined>(undefined);
  const routePath = hash.split("?")[0];
  const path = routePath === "#/" ? "#overview" : routePath;
  const sessions = useDemoSessions();

  const isRoleGate = path === "#/demo" || path === "#/demo/";
  const isGallery = path === "#/demo/cases" || path === "#/demo/owner";
  const demoStory = demoStoryRoute.exec(path);
  const match = caseRoute.exec(path);
  const isLinked = !!match?.[1];
  const basePrefix = isLinked ? "/linked" : "";
  const id = (match?.[3] || "SME1091") as SmeCaseId;
  const owner = match?.[2] === "owner";
  const portfolio = path === "#/rm";
  const staff = portfolio || (!!match && !owner);
  const trying = path === "#/try" || path === "#try";
  const isLiveApi = path === "#/live" || path.startsWith("#/live/");

  // Detect invalid case IDs and redirect cleanly to the shared gallery with notice
  const isInvalidCaseId =
    !isLiveApi &&
    !isRoleGate &&
    !isGallery &&
    !demoStory &&
    !match &&
    invalidCaseRoute.test(path);

  useEffect(() => {
    const route = () => setHash(location.hash);
    window.addEventListener("hashchange", route);
    return () => window.removeEventListener("hashchange", route);
  }, []);

  // Legacy demo route normalization (#/demo/{id}, /intro -> /step/1; /result -> /step/6)
  useEffect(() => {
    if (demoStory && !demoStory[3]) {
      const targetStep = demoStory[2] === "result" ? 6 : 1;
      window.history.replaceState(null, "", `#/demo/${demoStory[1]}/step/${targetStep}`);
      setHash(`#/demo/${demoStory[1]}/step/${targetStep}`);
    }
  }, [demoStory]);

  useEffect(() => {
    if (isInvalidCaseId) {
      setNotice(
        en
          ? "Case not found. Returned to the scenario selector."
          : "Không tìm thấy hồ sơ yêu cầu. Đã quay về chọn tình huống.",
      );
      window.history.replaceState(null, "", "#/demo/cases");
      setHash("#/demo/cases");
    }
  }, [isInvalidCaseId, en]);

  useEffect(() => {
    if (demoStory || match || portfolio) setNotice(undefined);
  }, [path]);

  useEffect(() => {
    const anchor = document.getElementById(path.slice(1));
    if (anchor && path !== "#overview") anchor.scrollIntoView();
    else if (!demoStory) window.scrollTo(0, 0);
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
    const label = en ? "Cash flow" : "Dòng tiền";
    const page =
      isLiveApi
        ? "Live API"
        : isRoleGate || isGallery || demoStory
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
    document.title = "CashCompass · " + page;
  }, [en, isLiveApi, isRoleGate, isGallery, demoStory, owner, staff, trying]);

  const header = {
    dark,
    toggle: () => setDark((d) => !d),
    switchLang: () => setEn((e) => !e),
  };

  const renderIndependentOwner = (caseId: SmeCaseId, tourOpts?: {
    activeTab: "cash" | "try" | "files" | "report";
    step: number;
    onTabChange: (tab: "cash" | "try" | "files" | "report") => void;
    onInteract: () => void;
  }) => {
    const st = sessions.sme.states[caseId];
    const hasBoth = st.consent.customer_data && st.consent.cic_app_c1;
    const verified = readVerifiedSmeAdvice(caseId, hasBoth);
    return (
      <Owner
        key={caseId + "-" + sessions.sme.gen}
        id={caseId}
        independentMode
        sessionGen={sessions.sme.gen}
        controlledTab={tourOpts?.activeTab}
        tourStep={tourOpts?.step}
        onTabChange={tourOpts?.onTabChange}
        onInteract={tourOpts?.onInteract}
        demoDelay={st.delay}
        onDelay={(d) => sessions.sme.setSim(caseId, { delay: d })}
        simExtra={st.extra}
        onExtraChange={(extra) => sessions.sme.setSim(caseId, { extra })}
        simExtended={st.extended}
        onExtendedChange={(extended) => sessions.sme.setSim(caseId, { extended })}
        consent={hasBoth}
        granularConsent={{
          customer_data: st.consent.customer_data,
          cic_app_c1: st.consent.cic_app_c1,
          cic_legal_c2: false,
        }}
        onToggleGranular={(k) => {
          if (k === "customer_data" || k === "cic_app_c1") {
            sessions.sme.setConsent(caseId, k, !st.consent[k]);
          }
        }}
        toggleConsent={() => sessions.sme.setBothConsents(caseId, !hasBoth)}
        sent={st.sent}
        mark={(files) => sessions.sme.setDocs(caseId, files)}
        locked={false}
        verifiedAdvice={verified}
        requested={st.requested}
        onRequestLoan={() => sessions.sme.requestLoan(caseId, sessions.sme.gen)}
        onResetSme={() => {
          sessions.sme.reset();
        }}
      />
    );
  };

  const activeDemoId = demoStory?.[1] as SmeCaseId | undefined;
  const activeStep = demoStory?.[3] ? Number(demoStory[3]) : demoStory?.[2] === "result" ? 6 : 1;

  return (
    <Language.Provider value={en}>
      <button
        type="button"
        className="cc-skip"
        onClick={() => document.querySelector<HTMLElement>("main")?.focus()}
      >
        {en ? "Skip to content" : "Đến nội dung chính"}
      </button>
      {staff ? <Header workspace {...header} /> : <PublicHeader {...header} />}

      {portfolio ? (
        <Portfolio
          key={"rm-" + sessions.rm.gen}
          session={sessions.rm.session}
          query={sessions.rm.query}
          setQuery={sessions.rm.setQuery}
          filter={sessions.rm.filter}
          setFilter={sessions.rm.setFilter}
          onResetRm={sessions.rm.reset}
          samplePreSeeded={sessions.rm.samplePreSeeded}
        />
      ) : match?.[2] === "forecast" ? (
        <ForecastGate
          session={isLinked ? sessions.linked.session : sessions.rm.session}
          key={path + "-" + (isLinked ? sessions.linked.gen : sessions.rm.gen)}
          guided={false}
          initialId={id}
          basePrefix={basePrefix}
          samplePreSeeded={!isLinked}
          onResetRm={isLinked ? sessions.linked.reset : sessions.rm.reset}
          initialMode={
            match[4] === "/compare"
              ? "/compare"
              : match[4] === "/sim"
                ? "/sim"
                : ""
          }
        />
      ) : match && owner && !isLinked ? (
        renderIndependentOwner(id)
      ) : match ? (
        <Advice
          key={path + "-" + (isLinked ? sessions.linked.gen : sessions.rm.gen)}
          id={id}
          session={isLinked ? sessions.linked.session : sessions.rm.session}
          owner={owner}
          reviewing={match[2] === "review"}
          independentRm={!isLinked}
          basePrefix={basePrefix}
          onResetRm={isLinked ? sessions.linked.reset : sessions.rm.reset}
        />
      ) : isRoleGate ? (
        <RoleGate />
      ) : isGallery ? (
        <CaseGallery notice={notice} onResetSme={sessions.sme.reset} />
      ) : activeDemoId && SME_CASE_IDS.includes(activeDemoId) ? (
        <Tour
          key={activeDemoId}
          id={activeDemoId}
          step={activeStep}
          requested={sessions.sme.states[activeDemoId].requested}
          hasBothConsents={
            sessions.sme.states[activeDemoId].consent.customer_data &&
            sessions.sme.states[activeDemoId].consent.cic_app_c1
          }
          delay={sessions.sme.states[activeDemoId].delay}
          onDelay={(d) => sessions.sme.setSim(activeDemoId, { delay: d })}
          onResetSme={() => sessions.sme.reset()}
          phone={(opts) => renderIndependentOwner(activeDemoId, opts)}
        />
      ) : isLiveApi ? (
        <Suspense
          fallback={
            <main className="wrap workspace">
              <p>{en ? "Loading Live API…" : "Đang tải Live API…"}</p>
            </main>
          }
        >
          <LiveApp embedded />
        </Suspense>
      ) : trying ? (
        <main className="cc-try">
          <Try />
        </main>
      ) : path.startsWith("#/") ? (
        <main className="wrap workspace">
          <h1>Không tìm thấy trang / Page not found</h1>
          <a className="button" href="#/demo">
            Chọn vai trò / Choose role
          </a>
        </main>
      ) : (
        <Overview />
      )}
      {!demoStory && !owner && <Disclaimer />}
    </Language.Provider>
  );
}

function ForecastGate({
  session,
  initialId,
  initialMode,
  guided,
  basePrefix,
  samplePreSeeded,
  onResetRm,
}: {
  session: ReturnType<typeof useSampleSession>;
  initialId: string;
  initialMode: "" | "/compare" | "/sim";
  guided: boolean;
  basePrefix: string;
  samplePreSeeded: boolean;
  onResetRm: () => void;
}) {
  const granted = !!session.files[initialId]?.state;
  if (!granted) {
    return (
      <main className="wrap workspace">
        <h1>Chưa có quyền xem hồ sơ nội bộ</h1>
        <p>
          Cần SME cấp quyền dữ liệu và CIC trước khi mở dự báo, so sánh hoặc mô phỏng nội bộ.
        </p>
        {samplePreSeeded ? (
          <button type="button" className="button" onClick={onResetRm}>
            Đặt lại phiên RM mẫu
          </button>
        ) : (
          <a className="button" href={`#${basePrefix}/advice/${initialId}`}>
            Xác nhận quyền dữ liệu
          </a>
        )}{" "}
        <a href="#/rm">Danh mục RM</a>
      </main>
    );
  }
  return (
    <Forecast
      key={initialId}
      initialId={initialId}
      initialMode={initialMode}
      guided={guided}
      basePrefix={basePrefix}
      samplePreSeeded={samplePreSeeded}
      allowed={Object.keys(session.files).filter((cid) => !!session.files[cid].state)}
    />
  );
}
