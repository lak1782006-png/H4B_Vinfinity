import { useEffect, useState } from "react";
import {
  cashcompassApi,
  getApiBaseUrl,
  type AuditLogResponse,
  type HealthResponse,
} from "./cashcompassApi";

export type BackendStatus = "idle" | "checking" | "online" | "offline";

interface BridgeState {
  status: BackendStatus;
  health: HealthResponse | null;
}

const PROBE_TIMEOUT_MS = 2500;
const PROBE_RETRY_MS = 30_000;

let state: BridgeState = { status: "idle", health: null };
let inflight: Promise<HealthResponse | null> | null = null;
let lastProbeAt = 0;
const listeners = new Set<() => void>();

function emit(): void {
  listeners.forEach((fn) => fn());
}

function setState(next: BridgeState): void {
  state = next;
  emit();
}

export function isLiveProbeAllowed(): boolean {
  if (typeof window === "undefined") return false;
  if (window.location.protocol === "file:") return false;
  const baseUrl = getApiBaseUrl();
  if (
    window.location.protocol === "https:" &&
    /^http:\/\/(?:localhost|127\.0\.0\.1)(?::\d+)?(?:\/|$)/i.test(baseUrl)
  ) {
    return false;
  }
  return true;
}

export async function probeBackend(force = false): Promise<HealthResponse | null> {
  if (!isLiveProbeAllowed()) {
    if (state.status !== "offline") setState({ status: "offline", health: null });
    return null;
  }
  if (!force && state.status === "online" && state.health) {
    return state.health;
  }
  if (!force && state.status === "offline" && Date.now() - lastProbeAt < PROBE_RETRY_MS) {
    return null;
  }
  if (inflight) return inflight;

  lastProbeAt = Date.now();
  setState({ status: "checking", health: state.health });
  inflight = (async () => {
    try {
      const res = await fetch(`${getApiBaseUrl()}/api/v1/health`, {
        method: "GET",
        headers: { Accept: "application/json" },
        cache: "no-store",
        signal: AbortSignal.timeout(PROBE_TIMEOUT_MS),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = (await res.json()) as Partial<HealthResponse>;
      if (data && data.status === "ok" && typeof data.version === "string") {
        const health = data as HealthResponse;
        setState({ status: "online", health });
        return health;
      }
      throw new Error("Invalid health payload");
    } catch {
      setState({ status: "offline", health: null });
      return null;
    } finally {
      inflight = null;
    }
  })();

  return inflight;
}

export function useBackendStatus() {
  const [, bump] = useState(0);

  useEffect(() => {
    const listener = () => bump((n) => n + 1);
    listeners.add(listener);
    if (state.status === "idle") {
      void probeBackend();
    }
    return () => {
      listeners.delete(listener);
    };
  }, []);

  return {
    status: state.status,
    online: state.status === "online",
    health: state.health,
    baseUrl: getApiBaseUrl(),
    recheck: () => {
      void probeBackend(true);
    },
  };
}

export async function mirrorConsentToBackend(
  smeId: string,
  customerData: boolean,
  cicAppC1: boolean,
): Promise<AuditLogResponse | null> {
  const h = await probeBackend();
  if (!h) return null;
  try {
    await cashcompassApi.updateConsent(smeId, {
      consent_type: "customer_data",
      granted: customerData,
      actor_id: smeId,
      note: customerData ? "Synced grant from UI" : "Synced withdraw from UI",
    });
    await cashcompassApi.updateConsent(smeId, {
      consent_type: "cic_app_c1",
      granted: cicAppC1,
      actor_id: smeId,
      note: cicAppC1 ? "Synced grant from UI" : "Synced withdraw from UI",
    });
    return await cashcompassApi.getAuditLog(smeId, "rm");
  } catch {
    return null;
  }
}

export async function mirrorWorkflowActionToBackend(
  smeId: string,
  action: { type: string; comment?: string; reviewDate?: string },
  note: string,
): Promise<AuditLogResponse | null> {
  const h = await probeBackend();
  if (!h) return null;
  try {
    if (action.type === "SUBMIT") {
      await cashcompassApi.updateConsent(smeId, {
        consent_type: "customer_data",
        granted: true,
        actor_id: smeId,
        note: "Auto-sync consent before submit",
      });
      await cashcompassApi.updateConsent(smeId, {
        consent_type: "cic_app_c1",
        granted: true,
        actor_id: smeId,
        note: "Auto-sync consent before submit",
      });
      await cashcompassApi.submitReview(smeId, {
        maker_id: "RM-01",
        narrative: "Trình thẩm định phương án từ dữ liệu hệ thống.",
        rm_notes: note.slice(0, 500),
      });
      return await cashcompassApi.getAuditLog(smeId, "rm");
    }

    if (
      action.type === "APPROVE" ||
      action.type === "REJECT" ||
      action.type === "REQUEST_CHANGES"
    ) {
      const latest = await cashcompassApi.analyzeCase(smeId, "rm");
      await cashcompassApi.decideReview(smeId, {
        checker_id: "Checker-02",
        action: action.type,
        comment: action.comment || "",
        review_date: action.reviewDate || null,
        expected_fingerprint_sha256: latest.governance.input_fingerprint_sha256,
        expected_authority_generation: latest.governance.authority_generation,
      });
      return await cashcompassApi.getAuditLog(smeId, "rm");
    }

    return await cashcompassApi.getAuditLog(smeId, "rm");
  } catch {
    return null;
  }
}
