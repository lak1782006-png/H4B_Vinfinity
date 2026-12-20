import { useCallback, useReducer, useRef, useState, type SetStateAction } from "react";
import { portfolioCase } from "../../workflow/portfolio";
import { samples } from "../advice/samples";
import type { GranularConsent } from "../advice/Advice";
import { readVerifiedSmeAdvice } from "./verifiedAdvice";

export const SME_CASE_IDS = ["SME0009", "SME1091", "SME0007", "SME1338"] as const;
export type SmeCaseId = (typeof SME_CASE_IDS)[number];

export type SmeCaseDraft = {
  consent: { customer_data: boolean; cic_app_c1: boolean };
  sent: string[];
  delay: number;
  extra: number;
  extended: boolean;
  requested: boolean;
  activeTab: string;
};

function makeInitialSme(): Record<string, SmeCaseDraft> {
  return Object.fromEntries(
    SME_CASE_IDS.map((id) => [
      id,
      {
        consent: { customer_data: false, cic_app_c1: false },
        sent: [],
        delay: 0,
        extra: 0,
        extended: false,
        requested: false,
        activeTab: "cash",
      },
    ]),
  );
}

type Draft = { done: boolean[]; note: string };

function makeSampleFiles(notify: () => void, preSeedConsent: boolean) {
  const files = Object.fromEntries(
    Object.keys(samples).map((id) => {
      const file = portfolioCase(id, notify);
      if (preSeedConsent) file.grant();
      return [id, file];
    }),
  );
  const consents: Record<string, GranularConsent> = Object.fromEntries(
    Object.keys(samples).map((id) => [
      id,
      {
        customer_data: preSeedConsent,
        cic_app_c1: preSeedConsent,
        cic_legal_c2: false,
      },
    ]),
  );
  return { files, consents };
}

/**
 * Three strictly isolated in-memory demo sessions mounted above the router:
 * - sme: Independent SME experience (consents OFF, reads offline-verified static advice after consent)
 * - rm: Independent RM & Checker experience (sample consents pre-seeded ONCE, never auto re-granted)
 * - linked: Secondary Audit cross-role session (Option A, preserves AC23 end-to-end flow)
 * Never imported by LiveApp.tsx. Never persisted to URL / localStorage / sessionStorage.
 */
export function useDemoSessions() {
  // --- 1. Independent SME Session ---
  const [smeGen, setSmeGen] = useState(0);
  const smeGenRef = useRef(0);
  const [smeStates, setSmeStates] = useState<Record<string, SmeCaseDraft>>(makeInitialSme);

  const patchSme = useCallback((id: string, fn: (prev: SmeCaseDraft) => SmeCaseDraft) => {
    setSmeStates((all) => {
      const prev = all[id];
      if (!prev) return all;
      return { ...all, [id]: fn(prev) };
    });
  }, []);

  const setSmeConsent = useCallback(
    (id: string, key: "customer_data" | "cic_app_c1", value: boolean) => {
      patchSme(id, (prev) => {
        const nextConsent = { ...prev.consent, [key]: value };
        const allowed = nextConsent.customer_data && nextConsent.cic_app_c1;
        return {
          ...prev,
          consent: nextConsent,
          sent: allowed ? prev.sent : [],
          requested: allowed ? prev.requested : false,
        };
      });
    },
    [patchSme],
  );

  const setSmeBothConsents = useCallback(
    (id: string, allowed: boolean) => {
      patchSme(id, (prev) => ({
        ...prev,
        consent: { customer_data: allowed, cic_app_c1: allowed },
        sent: allowed ? prev.sent : [],
        requested: allowed ? prev.requested : false,
      }));
    },
    [patchSme],
  );

  const setSmeSim = useCallback(
    (id: string, patch: Partial<Pick<SmeCaseDraft, "delay" | "extra" | "extended">>) => {
      patchSme(id, (prev) => ({ ...prev, ...patch }));
    },
    [patchSme],
  );

  const setSmeTab = useCallback(
    (id: string, tab: string) => {
      patchSme(id, (prev) => (prev.activeTab === tab ? prev : { ...prev, activeTab: tab }));
    },
    [patchSme],
  );

  const setSmeDocs = useCallback(
    (id: string, sent: string[]) => {
      patchSme(id, (prev) => ({ ...prev, sent }));
    },
    [patchSme],
  );

  const requestSmeLoan = useCallback(
    (id: string, expectedGen: number) => {
      if (smeGenRef.current !== expectedGen) return false;
      let accepted = false;
      setSmeStates((all) => {
        if (smeGenRef.current !== expectedGen) return all;
        const prev = all[id];
        if (!prev) return all;
        const stillAllowed = prev.consent.customer_data && prev.consent.cic_app_c1;
        const rec = readVerifiedSmeAdvice(id, stillAllowed);
        if (!rec || rec.status !== "APPROVED" || !rec.requestLoan) return all;
        accepted = true;
        return { ...all, [id]: { ...prev, requested: true } };
      });
      return accepted;
    },
    [],
  );

  const resetSme = useCallback(() => {
    smeGenRef.current += 1;
    setSmeGen(smeGenRef.current);
    setSmeStates(makeInitialSme());
  }, []);

  // --- 2. Independent RM & Checker Session (sample consents seeded ONCE) ---
  const [rmGen, setRmGen] = useState(0);
  const [, notifyRm] = useReducer((n: number) => n + 1, 0);
  const [rmStore, setRmStore] = useState(() => makeSampleFiles(notifyRm, true));
  const [rmEvidence, setRmEvidence] = useState<Record<string, string[]>>({});
  const [rmDrafts, setRmDrafts] = useState<Record<string, Draft>>({});
  const [rmQuery, setRmQuery] = useState("");
  const [rmFilter, setRmFilter] = useState("all");

  const setRmConsents = useCallback((next: SetStateAction<Record<string, GranularConsent>>) => {
    setRmStore((prev) => ({
      ...prev,
      consents: typeof next === "function" ? next(prev.consents) : next,
    }));
  }, []);

  const resetRm = useCallback(() => {
    setRmGen((g) => g + 1);
    setRmStore(makeSampleFiles(notifyRm, true));
    setRmEvidence({});
    setRmDrafts({});
    setRmQuery("");
    setRmFilter("all");
  }, []);

  // --- 3. Secondary Linked Audit Session (Option A — AC23) ---
  const [linkedGen, setLinkedGen] = useState(0);
  const [, notifyLinked] = useReducer((n: number) => n + 1, 0);
  const [linkedStore, setLinkedStore] = useState(() => makeSampleFiles(notifyLinked, false));
  const [linkedEvidence, setLinkedEvidence] = useState<Record<string, string[]>>({});
  const [linkedDrafts, setLinkedDrafts] = useState<Record<string, Draft>>({});

  const setLinkedConsents = useCallback((next: SetStateAction<Record<string, GranularConsent>>) => {
    setLinkedStore((prev) => ({
      ...prev,
      consents: typeof next === "function" ? next(prev.consents) : next,
    }));
  }, []);

  const resetLinked = useCallback(() => {
    setLinkedGen((g) => g + 1);
    setLinkedStore(makeSampleFiles(notifyLinked, false));
    setLinkedEvidence({});
    setLinkedDrafts({});
  }, []);

  return {
    sme: {
      gen: smeGen,
      states: smeStates,
      setConsent: setSmeConsent,
      setBothConsents: setSmeBothConsents,
      setSim: setSmeSim,
      setTab: setSmeTab,
      setDocs: setSmeDocs,
      requestLoan: requestSmeLoan,
      reset: resetSme,
    },
    rm: {
      gen: rmGen,
      query: rmQuery,
      setQuery: setRmQuery,
      filter: rmFilter,
      setFilter: setRmFilter,
      reset: resetRm,
      samplePreSeeded: true as const,
      session: {
        evidence: rmEvidence,
        record: setRmEvidence,
        drafts: rmDrafts,
        save: setRmDrafts,
        files: rmStore.files,
        consents: rmStore.consents,
        setConsents: setRmConsents,
      },
    },
    linked: {
      gen: linkedGen,
      reset: resetLinked,
      session: {
        evidence: linkedEvidence,
        record: setLinkedEvidence,
        drafts: linkedDrafts,
        save: setLinkedDrafts,
        files: linkedStore.files,
        consents: linkedStore.consents,
        setConsents: setLinkedConsents,
      },
    },
  };
}

export type DemoSessions = ReturnType<typeof useDemoSessions>;
