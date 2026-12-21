import { test, expect } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

test.use({ offline: false });

test("isolated live build, FastAPI /api/v1/* failures and strict schema", async ({ page: p }) => {
  const assets = path.resolve("dist-live");
  const jsFiles = fs.readdirSync(path.join(assets, "assets")).filter((n) => n.endsWith(".js"));
  expect(jsFiles.length).toBeGreaterThan(0);
  for (const name of jsFiles) {
    const text = fs.readFileSync(path.join(assets, "assets", name), "utf8");
    expect(text).not.toContain("AR-SME1091-0061");
    expect(text).not.toContain("P-VPB-FACT");
    expect(text).not.toContain("cashCompassSamples");
  }

  let mode = "403";
  const calls = [];
  await p.addInitScript(() => {
    window.localStorage.setItem("cc.api_base_url", "http://sandbox.test");
  });

  await p.route("http://sandbox.test/**", async (r) => {
    const u = new URL(r.request().url());
    if (u.pathname.startsWith("/api/")) {
      calls.push(u.pathname);
      if (u.pathname === "/api/v1/health") {
        return r.fulfill({
          json: {
            status: "ok",
            version: "0.3.0-agent-ml-live",
            contract_mode: "hybrid_live",
            sqlite_available: false,
            demo_cases: ["SME1234"],
          },
        });
      }
      if (u.pathname === "/api/v1/cases") {
        return r.fulfill({
          json: {
            total: 1,
            cases: [
              {
                sme_id: "SME1234",
                display_name: "SME1234 · FMCG",
                loai_hinh: "Doanh nghiệp",
                nganh: "FMCG",
                pham_vi_tu_van: "thi_truong",
                is_demo_case: true,
                demo_label: "Test",
                need_with_buffer_26w_vnd: 0,
                days_until_need_date: null,
                recommendation_type: null,
                review_status: "DRAFT",
                advice_visible: false,
              },
            ],
          },
        });
      }
      if (u.pathname === "/api/v1/cases/SME1234/analyze") {
        if (mode === "403") return r.fulfill({ status: 403, json: { detail: "Forbidden" } });
        if (mode === "404") return r.fulfill({ status: 404, json: { detail: "Not found" } });
        if (mode === "409") return r.fulfill({ status: 409, json: { detail: "SLA Lock" } });
        if (mode === "bad") return r.fulfill({ contentType: "text/html", body: "invalid" });
        if (mode === "empty") return r.fulfill({ json: {} });
        if (mode === "identity") {
          return r.fulfill({
            json: {
              sme_id: "OTHER",
              role: "rm",
              case_summary: {},
              cashflow_26w: [],
              gap_metrics: {},
              ml_signals: {},
              decision: null,
              missing_data_notices: [],
              trace: {},
              governance: {},
            },
          });
        }
        return r.fulfill({ status: 500, json: { detail: "Server error" } });
      }
      return r.fulfill({ status: 404, json: { detail: "Unknown API path" } });
    }
    const f = path.join(assets, u.pathname === "/" ? "/index.html" : u.pathname);
    if (!fs.existsSync(f)) return r.fulfill({ status: 404 });
    await r.fulfill({
      path: f,
      contentType: f.endsWith(".js")
        ? "application/javascript"
        : f.endsWith(".css")
          ? "text/css"
          : f.endsWith(".html")
            ? "text/html"
            : "font/woff2",
    });
  });

  await p.goto("http://sandbox.test/");
  await p.getByRole("button", { name: "Kết nối / Kiểm tra" }).click();
  await expect(p.getByText("SME1234", { exact: true })).toBeVisible();

  for (const m of ["403", "404", "409", "bad", "empty", "identity", "500"]) {
    mode = m;
    await p.getByRole("button", { name: "Mở hồ sơ" }).click();
    await expect(p.getByRole("alert")).toBeVisible();
    await expect(p.locator("main")).not.toContainText("4.035.000.000");
    await expect(p.getByText("Chỉ số khoảng trống dòng tiền 26 tuần")).toHaveCount(0);
  }

  expect(calls.length).toBeGreaterThan(0);
  expect(calls.every((c) => c.startsWith("/api/v1/"))).toBe(true);
  await p.screenshot({ path: "evidence/live-failure.png" });
});
