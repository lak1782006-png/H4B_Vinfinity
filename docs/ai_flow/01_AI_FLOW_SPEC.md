# 01 — Đặc tả AI Flow: Kiến trúc 3 Tầng Phòng Thủ (`D-10`)

> **Kiểm chứng cách bạn đang hiểu:** Bạn hiểu đúng **85%**. Điểm cực kỳ quan trọng cần giữ chặt: **3 model ML KHÔNG nói chuyện trực tiếp với Gemini/OpenAI**. Giữa Tầng ML và Tầng LLM bắt buộc có **Lõi Python tất định (`src/core/`)** làm bộ tính toán chuẩn và trọng tài kiểm chứng số (`verify_numbers()`), đảm bảo 0% bịa số liệu.

---

## 1. Luồng Chạy Tổng Thể (Data → Core → LLM → API)

```mermaid
flowchart TD
    DATA["SQLite (1.350 ho so) / 4 Ca Demo"] --> T1["Tang 1: 3 Model ML Local (src/ml/*.joblib, <50ms)"]
    DATA --> T2["Tang 2: Loi Python Tat dinh (src/core/: B(k), Phu luc A, MILP, CFaR)"]
    T1 -->|"Seasonal Overlay + Risk Score + Anomaly Flag"| T2
    T2 -->|"Feature sach (khong nhan gia)"| T1
    T2 -->|"Read-only Tools & So lieu chuan"| T3A["Tang 3A: Financial Advisory Agent (Bien dich so lieu)"]
    T3A -->|"Kiem tra luat + verify_numbers()"| T3B["Tang 3B: Legal & Compliance Critic + Legal RAG"]
    T3B -->|"LLMGateway (Gemini -> OpenAI -> Deterministic)"| API["backend/main.py (FastAPI + Layer C B2-B5 + Audit SHA-256)"]
```

---

## 2. Chi tiết 3 Tầng trong AI Flow

| Tầng | Thành phần | Nhiệm vụ cụ thể | Ràng buộc cứng |
| :--- | :--- | :--- | :--- |
| **Tầng 1: Tín hiệu Dữ liệu & Vòng đời ML (`src/ml/` theo `D-13`, BRD §9.3C)** | 1. **Seasonal Profile + Preset (`Cold-Start` → `Adaptive`)**<br>2. **Cashflow Health Score (`Cold-Start` → `Adaptive LightGBM`)**<br>3. **Isolation Forest / `median-MAD` (thuần quá khứ)** | • Chế độ 1 Cold-Start: Trích hồ sơ mùa vụ lịch sử 12 tháng thành Preset What-If (`revenue_shock_pct`), chấm `Cashflow Health Score` 0–100 minh bạch cho HKD (không dùng CIC/BCTC, không quy ra PD), và quét bất thường sao kê quá khứ (`rut_von_chu`) không dùng 26 tuần tương lai.<br>• Chế độ 2 Adaptive (Phase 2 VPBank): Cổng mở khóa khi đủ `≥ 24–36` tháng & nhãn `90+ DPD` độc lập. | Tuân thủ BRD §9.3C: `0` nhãn giả, `0` rò rỉ tương lai, **không** tuyên bố AUC/hit-rate ở Vòng 2, **không** ghi đè `B(k)` hay Phụ lục A (P0 invariance test). |
| **Tầng 2: Lõi Python (`src/core/`)** | Engine tất định `R-01..R-25`, `R-18` SciPy MILP, Monte Carlo CFaR | • Tính dòng tiền 26 tuần `50/50`, lọc 10 luật Phụ lục A `684/684`.<br>• Chặn lỗ cấu trúc `R-19` (`SME0007`) & cờ `R-19b` (20 HKD `PERSISTENT_GAP`).<br>• Tối ưu ghép 2 gói (`R-18`) + chạy CFaR `P50/P90/P95`. | Mọi con số đưa ra UI và LLM đều lấy từ tầng này (sai số `0%`). |
| **Tầng 3: 2 Vai trò LLM (`src/agent/` + `knowledge/`)** | `LLMGateway` (`gemini-4-hydrogen` `store=False` → `gpt-4o-mini` fallback → Deterministic) | • **Vai trò 1 — Advisory (Biên dịch ngôn ngữ tự nhiên):** Dual-Persona (*Chủ HKD* dễ hiểu vs *Credit Reviewer* kỹ thuật), 8 read-only tools, What-If & RM Call-Note Parser.<br>• **Vai trò 2 — Legal & Compliance Critic:** Tra `knowledge/legal_corpus.json` (Luật 32/2024, TT 39/29, TT 31/2024, PDPL 91/2025), PII-First Masking, quét Injection đa lượt, cách ly số user tự nhập, `verify_numbers()`, khóa Pre-Approval. | LLM **không tự tính toán**, **không tự duyệt vay**, không lưu prompt trên server nhà cung cấp (`store=False`). |

---

## 3. Hiện trạng Code (`20/12`) vs Phần Làm Tiếp (`20–23/12`)
- **Đã chạy xong:** [llm_gateway.py](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/src/agent/llm_gateway.py), `src/core/` (`50/50 & 684/684`), [legal_corpus.json](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/knowledge/legal_corpus.json) (`2026.12.20-v2-audited`), `src/agent/` (`legal_rag.py`, `tools.py` 8 tools, `orchestrator.py` 2 vai trò Advisory/Critic), `src/ml/` (`D-13` Cold-Start → Adaptive ML: `gates.py`, `seasonal_profile.py`, `cashflow_health.py`, `anomaly_screener.py`, `pipeline.py`, `ML_AVG=0,891ms`), nối toàn bộ vào [backend/main.py](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/backend/main.py) (`0.3.0-agent-ml-live`) — **41/41 pytest, 0 lỗi ruff, batch 1.350 hồ sơ khớp 100%**.
- **Làm tiếp:** Ngày 5 (`20/12`) tích hợp PR `frontend/` (`M01–M05`, `L01–L02`) & UAT 4 ca demo → Ngày 6–8 (`21–23/12`) hoàn thiện `#6 Sequence`, `#7 API Spec`, `#8 Prompt Engineering PDF`, `#10 README`, `#11 Video Demo` & đóng băng commit hash.
