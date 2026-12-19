"""Build Deliverable #7: API Specification (OpenAPI JSON, YAML, and Theme Kit v1.0 PDF).

Auto-generates 100% of endpoint and component schema documentation directly from
`backend.main.app.openapi()` so docs stay permanently synced with the live code.
"""

from __future__ import annotations

import html
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.main import app, health

OUT_DIR = ROOT / "deliverables" / "07_API_Specification"
OUT_JSON = OUT_DIR / "VINfinity_API_Specification.openapi.json"
OUT_YAML = OUT_DIR / "VINfinity_API_Specification.openapi.yaml"
OUT_PDF = OUT_DIR / "VINfinity_API Specification.pdf"
TMP_HTML = ROOT / "logs" / "api_spec.html"

BROWSER_CANDIDATES = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
]


def _find_browser() -> Path:
    for path in BROWSER_CANDIDATES:
        if path.exists():
            return path
    raise FileNotFoundError("Không tìm thấy Google Chrome hoặc Microsoft Edge để xuất PDF.")


def _git_short_hash() -> str:
    res = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    return res.stdout.strip() if res.returncode == 0 and res.stdout.strip() else "unknown"


def _schema_label(schema: dict[str, Any] | None) -> str:
    if not schema:
        return "—"
    if "$ref" in schema:
        return str(schema["$ref"]).rsplit("/", 1)[-1]
    t = schema.get("type")
    if t == "array":
        return f"array<{_schema_label(schema.get('items'))}>"
    if "anyOf" in schema:
        parts = [_schema_label(s) for s in schema["anyOf"] if isinstance(s, dict)]
        return " | ".join(p for p in parts if p != "null") + (
            "?" if any(isinstance(s, dict) and s.get("type") == "null" for s in schema["anyOf"]) else ""
        )
    if "const" in schema:
        return repr(schema["const"])
    if "enum" in schema:
        return "enum(" + ", ".join(str(v) for v in schema["enum"][:4]) + (
            ", …" if len(schema["enum"]) > 4 else ""
        ) + ")"
    return str(t or "object")


def _render_endpoint_rows(spec: dict[str, Any]) -> tuple[str, int]:
    rows: list[str] = []
    count = 0
    for path, methods in spec.get("paths", {}).items():
        for method, meta in methods.items():
            m_upper = method.upper()
            if m_upper not in ("GET", "POST", "PUT", "PATCH", "DELETE"):
                continue
            count += 1
            tags = ", ".join(meta.get("tags", [])) or "—"
            summary = meta.get("summary") or meta.get("operationId") or "—"
            params = meta.get("parameters", [])
            param_str = ", ".join(
                f"{p.get('name')} ({p.get('in')}{'*' if p.get('required') else ''})"
                for p in params
            ) or "—"
            req_schema = "—"
            req_body = meta.get("requestBody", {}).get("content", {}).get("application/json", {})
            if req_body:
                req_schema = _schema_label(req_body.get("schema"))
            resp_schema = "—"
            ok_resp = (
                meta.get("responses", {})
                .get("200", {})
                .get("content", {})
                .get("application/json", {})
            )
            if ok_resp:
                resp_schema = _schema_label(ok_resp.get("schema"))
            badge_cls = f"m-{m_upper.lower()}"
            rows.append(
                "<tr>"
                f"<td><span class='method {badge_cls}'>{html.escape(m_upper)}</span></td>"
                f"<td><code>{html.escape(path)}</code></td>"
                f"<td>{html.escape(tags)}</td>"
                f"<td>{html.escape(summary)}</td>"
                f"<td><small>{html.escape(param_str)}</small></td>"
                f"<td><code>{html.escape(req_schema)}</code></td>"
                f"<td><code>{html.escape(resp_schema)}</code></td>"
                "</tr>"
            )
    return "\n".join(rows), count


def _render_component_tables(spec: dict[str, Any]) -> str:
    schemas = spec.get("components", {}).get("schemas", {})
    blocks: list[str] = []
    for name in sorted(schemas.keys()):
        body = schemas[name]
        if "enum" in body:
            vals = ", ".join(f"<code>{html.escape(str(v))}</code>" for v in body["enum"])
            blocks.append(
                f"<div class='schema-card'>"
                f"<div class='schema-head'><code>{html.escape(name)}</code> "
                f"<span class='tag-pill'>enum</span></div>"
                f"<div class='schema-body'>{vals}</div></div>"
            )
            continue
        props = body.get("properties", {})
        required = set(body.get("required", []))
        if not props:
            continue
        prop_rows: list[str] = []
        for field_name, field_schema in props.items():
            req_mark = "Có" if field_name in required else "Không"
            default_val = field_schema.get("default")
            default_str = "—" if "default" not in field_schema else str(default_val)
            if len(default_str) > 36:
                default_str = default_str[:33] + "…"
            prop_rows.append(
                "<tr>"
                f"<td><code>{html.escape(field_name)}</code></td>"
                f"<td><code>{html.escape(_schema_label(field_schema))}</code></td>"
                f"<td>{req_mark}</td>"
                f"<td><small>{html.escape(default_str)}</small></td>"
                "</tr>"
            )
        blocks.append(
            f"<div class='schema-card'>"
            f"<div class='schema-head'><code>{html.escape(name)}</code></div>"
            "<table class='mini'><thead><tr><th>Trường</th><th>Kiểu</th><th>Bắt buộc</th><th>Mặc định</th></tr></thead>"
            f"<tbody>{''.join(prop_rows)}</tbody></table></div>"
        )
    return "\n".join(blocks)


def build_html(spec: dict[str, Any], endpoint_count: int, commit_hash: str) -> str:
    info = spec.get("info", {})
    app_ver = str(info.get("version", ""))
    health_ver = health().version
    today = datetime.now().strftime("%d/%m/%Y")
    ep_rows, _ = _render_endpoint_rows(spec)
    schema_blocks = _render_component_tables(spec)
    schema_count = len(spec.get("components", {}).get("schemas", {}))

    return f"""<!doctype html>
<html lang="vi">
<head>
  <meta charset="UTF-8" />
  <title>CashCompass — API Specification (Deliverable #7)</title>
  <style>
    @page {{ size: A4 landscape; margin: 10mm 11mm; }}
    :root {{
      --forest: #063729;
      --emerald: #009B4D;
      --crimson: #C8102E;
      --gold: #C99A2E;
      --ink: #1B2A24;
      --muted: #52665E;
      --border: #D2DDD7;
      --bg-soft: #F4F8F6;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      font-family: "Segoe UI", Arial, sans-serif;
      color: var(--ink);
      margin: 0;
      font-size: 8.5pt;
      line-height: 1.38;
    }}
    .hero {{
      background: linear-gradient(135deg, var(--forest) 0%, #0A4F3B 100%);
      color: #FFFFFF;
      padding: 18px 22px;
      border-radius: 10px;
      border-bottom: 4px solid var(--gold);
      margin-bottom: 12px;
    }}
    .hero-top {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-size: 7.8pt;
      letter-spacing: 0.4px;
      color: #F5D98E;
      font-weight: 600;
    }}
    .badge {{
      background: rgba(201,154,46,0.22);
      border: 1px solid var(--gold);
      color: #FFF4D2;
      padding: 3px 9px;
      border-radius: 99px;
      font-size: 7.4pt;
    }}
    h1 {{ margin: 8px 0 4px; font-size: 18pt; letter-spacing: -0.2px; }}
    .sub {{ margin: 0 0 10px; color: #DDECE5; font-size: 9.2pt; }}
    .meta {{
      display: flex;
      flex-wrap: wrap;
      gap: 16px;
      font-size: 8pt;
      color: #E9F4EF;
      border-top: 1px solid rgba(255,255,255,0.18);
      padding-top: 8px;
    }}
    h2 {{
      font-size: 11pt;
      color: var(--forest);
      border-left: 4px solid var(--emerald);
      padding-left: 8px;
      margin: 14px 0 7px;
      page-break-after: avoid;
    }}
    .grid-3 {{
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 10px;
      margin-bottom: 10px;
    }}
    .card {{
      background: var(--bg-soft);
      border: 1px solid var(--border);
      border-top: 3px solid var(--forest);
      border-radius: 7px;
      padding: 9px 11px;
    }}
    .card.layer-b {{ border-top-color: var(--gold); }}
    .card.layer-c {{ border-top-color: var(--crimson); }}
    .card h3 {{ margin: 0 0 4px; font-size: 9pt; color: var(--forest); }}
    .card p {{ margin: 0; font-size: 7.9pt; color: var(--muted); }}
    table {{
      width: 100%;
      border-collapse: collapse;
      margin-bottom: 10px;
      font-size: 7.6pt;
    }}
    th {{
      background: var(--forest);
      color: #FFFFFF;
      text-align: left;
      padding: 5px 6px;
      border: 1px solid var(--forest);
      font-weight: 600;
    }}
    td {{
      border: 1px solid var(--border);
      padding: 4.5px 6px;
      vertical-align: top;
    }}
    tr:nth-child(even) td {{ background: #F9FBFA; }}
    code {{
      font-family: "Consolas", "Courier New", monospace;
      font-size: 7.3pt;
      background: #EDF3F0;
      padding: 0.5px 3px;
      border-radius: 3px;
      color: #0D3D2E;
    }}
    .method {{
      display: inline-block;
      padding: 1.5px 6px;
      border-radius: 4px;
      font-weight: 700;
      font-size: 6.8pt;
      color: #FFFFFF;
    }}
    .m-get {{ background: var(--emerald); }}
    .m-post {{ background: #1D5FA7; }}
    .m-put, .m-patch {{ background: var(--gold); color: #2B1F03; }}
    .m-delete {{ background: var(--crimson); }}
    .schema-grid {{
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 8px;
    }}
    .schema-card {{
      border: 1px solid var(--border);
      border-radius: 6px;
      overflow: hidden;
      break-inside: avoid;
      page-break-inside: avoid;
    }}
    .schema-head {{
      background: #EEF4F1;
      padding: 4px 8px;
      border-bottom: 1px solid var(--border);
      font-weight: 700;
    }}
    .schema-body {{ padding: 6px 8px; line-height: 1.6; }}
    .tag-pill {{
      background: var(--gold);
      color: #2B1F03;
      border-radius: 99px;
      font-size: 6.5pt;
      padding: 1px 6px;
      margin-left: 4px;
    }}
    table.mini {{ margin: 0; font-size: 7pt; }}
    table.mini th {{ background: #2D5A4B; border-color: #2D5A4B; padding: 3px 5px; }}
    table.mini td {{ padding: 2.5px 5px; }}
    .footer {{
      margin-top: 10px;
      padding-top: 6px;
      border-top: 1px solid var(--border);
      display: flex;
      justify-content: space-between;
      font-size: 7.4pt;
      color: var(--muted);
    }}
    .page-break {{ page-break-before: always; }}
  </style>
</head>
<body>
  <div class="hero">
    <div class="hero-top">
      <span>HACK4BIZ 2026 ROUND 2 · TOPIC 1 (VPBANK) · DELIVERABLE #7</span>
      <span class="badge">AUTO-GENERATED FROM FASTAPI OPENAPI</span>
    </div>
    <h1>CashCompass — Đặc tả API (REST v1)</h1>
    <p class="sub">{html.escape(str(info.get("description", "")))}</p>
    <div class="meta">
      <span><strong>Đội thi:</strong> Team VINfinity</span>
      <span><strong>OpenAPI:</strong> {html.escape(str(spec.get("openapi", "3.1.0")))}</span>
      <span><strong>App version:</strong> {html.escape(app_ver)}</span>
      <span><strong>Health version:</strong> {html.escape(health_ver)}</span>
      <span><strong>Git commit:</strong> <code>{html.escape(commit_hash)}</code></span>
      <span><strong>Endpoints:</strong> {endpoint_count}</span>
      <span><strong>Schemas:</strong> {schema_count}</span>
      <span><strong>Ngày xuất:</strong> {today}</span>
    </div>
  </div>

  <h2>1. Tổng quan Kiến trúc 3 Lớp (A + B + C)</h2>
  <div class="grid-3">
    <div class="card">
      <h3>Layer A — Lõi Tài chính Tất định</h3>
      <p><code>src/core/</code>: Dòng tiền 26 tuần B(k), 10 luật Phụ lục A, tối ưu ghép kênh R-18 (SciPy MILP), Monte Carlo CFaR, R-19/R-19b, What-If (<code>invoice_id</code>/<code>bill_id</code>).</p>
    </div>
    <div class="card layer-b">
      <h3>Layer B — D-13 Cold-Start ML &amp; AI Flow</h3>
      <p><code>src/ml/</code> (mùa vụ lịch sử, Cashflow Health Score 0–100, lọc bất thường <code>robust_mad</code>/<code>isolation_forest</code>) + <code>src/agent/</code> (8 read-only tools, Advisory/Critic, Legal RAG).</p>
    </div>
    <div class="card layer-c">
      <h3>Layer C — Quản trị &amp; Tuân thủ (B1–B5)</h3>
      <p>Consent tách rời C1/C2, Monotonic Re-Masking, Maker ≠ Checker, Pre-Decision Lock (HTTP 409), PII-First Masking, <code>verify_numbers()</code>, Audit SHA-256 nối chuỗi.</p>
    </div>
  </div>

  <h2>2. Danh sách Endpoints (Sinh tự động từ <code>app.openapi()</code>)</h2>
  <table>
    <thead>
      <tr>
        <th style="width:6%;">Method</th>
        <th style="width:24%;">Path</th>
        <th style="width:10%;">Tag</th>
        <th style="width:16%;">Tóm tắt</th>
        <th style="width:18%;">Tham số (query/path/header)</th>
        <th style="width:13%;">Request Body</th>
        <th style="width:13%;">Response 200</th>
      </tr>
    </thead>
    <tbody>
      {ep_rows}
    </tbody>
  </table>

  <h2>3. HTTP Headers &amp; Cơ chế Bảo vệ</h2>
  <table>
    <thead>
      <tr>
        <th style="width:22%;">Header</th>
        <th style="width:10%;">Hướng</th>
        <th style="width:68%;">Ý nghĩa &amp; Ghi chú Vòng 2</th>
      </tr>
    </thead>
    <tbody>
      <tr><td><code>X-Actor-SME-ID</code></td><td>Request</td><td>Header mô phỏng định danh SME (<code>O-12</code>; production sẽ thay bằng JWT/SSO). Nếu gửi giá trị khác <code>sme_id</code> trên path hoặc toàn khoảng trắng → chặn cứng <strong>HTTP 403</strong> và ghi audit <code>IDOR_CROSS_TENANT_BLOCKED</code>.</td></tr>
      <tr><td><code>Idempotency-Key</code></td><td>Request</td><td>Hỗ trợ trên <code>/consent</code>, <code>/review/submit</code>, <code>/review/decide</code>. Gửi lại cùng payload trả response cũ; khác payload → <strong>HTTP 409</strong>. Cache bị xóa khi rút consent, trình vòng mới hoặc Reject/Request Changes.</td></tr>
      <tr><td><code>X-Request-ID</code></td><td>Response</td><td>Mã truy vết gắn vào mọi response <code>/api/v1/*</code> (tự sinh UUID ngắn nếu client không truyền).</td></tr>
      <tr><td><code>X-Process-Time-Ms</code></td><td>Response</td><td>Thời gian xử lý server tính bằng mili-giây do middleware observability gắn vào.</td></tr>
    </tbody>
  </table>

  <h2>4. Bảng Mã Lỗi HTTP Nghiệp vụ &amp; Bảo mật</h2>
  <table>
    <thead>
      <tr>
        <th style="width:10%;">Mã lỗi</th>
        <th style="width:28%;">Endpoints áp dụng</th>
        <th style="width:62%;">Nguyên nhân &amp; Quy tắc kích hoạt</th>
      </tr>
    </thead>
    <tbody>
      <tr><td><strong>403</strong></td><td><code>/analyze</code>, <code>/report</code>, <code>/what-if</code>, <code>/call-note</code>, <code>/chat</code>, <code>/audit</code>, <code>/consent</code>, <code>/review/decide</code></td><td>Vi phạm <strong>Maker = Checker</strong> (nguyên tắc 4 mắt, đối chiếu ID đã chuẩn hóa NFKC/zero-width/casefold); truy cập chéo <strong>IDOR</strong> (<code>X-Actor-SME-ID != sme_id</code>); hoặc <code>role=sme</code> truy cập <code>/report</code> / <code>/what-if</code> khi <code>advice_visible=false</code>.</td></tr>
      <tr><td><strong>404</strong></td><td>Các endpoints có <code>{{sme_id}}</code> hoặc <code>scenario_id</code></td><td>Không tìm thấy <code>sme_id</code> trong SQLite / bộ 4 ca demo fallback, hoặc <code>scenario_id</code> không tồn tại khi phân tích / đóng băng trình duyệt.</td></tr>
      <tr><td><strong>409</strong></td><td><code>/consent</code>, <code>/review/submit</code>, <code>/review/decide</code></td><td>Xung đột <code>Idempotency-Key</code>; thiếu consent <code>customer_data</code> + <code>cic_app_c1</code>; chưa xác nhận <code>r19b_a01_verified=true</code> với hồ sơ cờ <strong>R-19b</strong>; trạng thái khác <code>PENDING_REVIEW</code>; <code>review_date &lt; reference_date</code> (backdate); Reject/Request Changes thiếu lý do (<strong>AC-08-01b</strong>); lệch <code>fingerprint_sha256</code> hoặc <code>authority_generation</code>; vi phạm khóa SLA cứng <strong>AC-08-03</strong> (<code>review_date + lead &gt; need_date</code>).</td></tr>
      <tr><td><strong>422</strong></td><td>Tất cả endpoints validate body; <code>/what-if</code>; <code>/review/submit</code></td><td>Lỗi schema Pydantic; <code>maker_id</code>/<code>checker_id</code> rỗng/chỉ chứa ký tự vô hình; <code>invoice_id</code>/<code>bill_id</code> không hợp lệ (<code>selector_error</code>); narrative chứa ngôn ngữ khẳng định duyệt vay hoặc số liệu không khớp Engine (<strong>AC-08-04a</strong> / <code>verify_numbers()</code>).</td></tr>
      <tr><td><strong>429</strong></td><td>Mọi endpoint <code>/api/v1/*</code></td><td>Vượt ngưỡng sliding-window rate limit theo IP (biến môi trường <code>RATE_LIMIT_PER_MIN</code>, mặc định <code>120</code> req/phút).</td></tr>
    </tbody>
  </table>

  <div class="page-break"></div>
  <h2>5. Component Schemas (<code>components.schemas</code> — {schema_count} mô hình)</h2>
  <div class="schema-grid">
    {schema_blocks}
  </div>

  <div class="footer">
    <span><strong>CashCompass</strong> — Team VINfinity (Hack4Biz 2026 Round 2) · OpenAPI Spec: <code>VINfinity_API_Specification.openapi.json / .yaml</code></span>
    <span>Theme Kit v1.0 · Sinh tự động từ commit <code>{html.escape(commit_hash)}</code></span>
  </div>
</body>
</html>
"""


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    TMP_HTML.parent.mkdir(parents=True, exist_ok=True)

    spec = app.openapi()
    OUT_JSON.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
    OUT_YAML.write_text(
        yaml.safe_dump(spec, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )

    _, endpoint_count = _render_endpoint_rows(spec)
    commit_hash = _git_short_hash()
    TMP_HTML.write_text(build_html(spec, endpoint_count, commit_hash), encoding="utf-8")

    browser = _find_browser()
    cmd = [
        str(browser),
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={OUT_PDF.resolve()}",
        TMP_HTML.resolve().as_uri(),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0 or not OUT_PDF.exists() or OUT_PDF.stat().st_size == 0:
        raise RuntimeError(
            f"Xuất PDF thất bại (code={res.returncode}): {res.stderr or res.stdout}"
        )

    print(f"ENDPOINTS: {endpoint_count} | SCHEMAS: {len(spec.get('components', {}).get('schemas', {}))}")
    print(f"OK: {OUT_JSON} ({OUT_JSON.stat().st_size} bytes)")
    print(f"OK: {OUT_YAML} ({OUT_YAML.stat().st_size} bytes)")
    print(f"OK: {OUT_PDF} ({OUT_PDF.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
