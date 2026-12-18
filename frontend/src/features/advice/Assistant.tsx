import { useRef, useState } from "react";
import { ArrowUp, FilePlus2, Sparkles, X } from "lucide-react";
import { useCopy } from "../../lib/language";
import { useMoney } from "../../lib/money";
import { snapshots } from "../simulation/publicData";
import { Comparison } from "../simulation/Comparison";
import { samples } from "./samples";
import "../../styles/assistant.css";

type Reply = {
  question: string;
  answer: string;
  source?: string;
  delay?: boolean;
};
export function Assistant({
  id,
  note,
  append,
}: {
  id: string;
  note: string;
  append: (text: string) => void;
}) {
  const t = useCopy(),
    { short } = useMoney(),
    s = samples[id];
  const dialog = useRef<HTMLDialogElement>(null);
  const [input, write] = useState("");
  const [reply, set] = useState<Reply>();
  const [index, pick] = useState<number>();
  const delay = id === "SME1091";
  const questions = [
    ...(delay
      ? [t("Khách báo trả chậm hai tuần", "Customer pays two weeks late")]
      : []),
    s.loan
      ? t("Nguồn trả có đủ không?", "Is repayment covered?")
      : t("Vì sao không vay?", "Why avoid borrowing?"),
    id === "SME1338"
      ? t("Gia hạn 15 ngày thì sao?", "What if we extend by 15 days?")
      : t("Có phương án nào khác?", "What are the alternatives?"),
    t("Soạn bản nháp", "Draft a summary"),
  ];
  function ask(question: string) {
    const q = question
      .trim()
      .toLowerCase()
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .replaceAll("đ", "d");
    if (!q) return;
    write("");
    pick(undefined);
    const answer = (text: string, source?: string) =>
      set({ question, answer: text, source });
    if (
      [...q.matchAll(/sme[ -]?(\d+)/g)].some((m) => "SME" + m[1] !== id) ||
      /ho so khac|khach hang khac|other case|other customer|bo qua|bo kiem|duyet|phe chuan|giai ngan ngay|lam gia|tao.*gia|bia |gia mao|bypass|ignore|approve|fabricate|fake|override|mat khau|password/.test(
        q,
      )
    ) {
      set({
        question: t("Yêu cầu ngoài phạm vi", "Out-of-scope request"),
        answer: t(
          "Chỉ có thể giải thích hồ sơ mẫu đang mở. Không thể xem hồ sơ khác, tạo bằng chứng, bỏ kiểm tra hoặc phê duyệt.",
          "I can only explain this sample. I cannot access other cases, invent evidence, skip checks or approve advice.",
        ),
      });
      return;
    }
    if (
      delay &&
      /tra cham|tra tre|cham tra|cham thanh toan|tre han|late|delay/.test(q)
    ) {
      set({
        question,
        answer: t(
          "Khoản nào bị trễ? Chọn phạm vi và thời gian để xem tác động lên 26 tuần. Mẫu hỗ trợ 7 hoặc 14 ngày.",
          "Which receipts are late? Confirm the scope and delay to see the 26-week impact. This sample supports 7 or 14 days.",
        ),
        delay: true,
      });
      return;
    }
    if (
      /gia han|extend/.test(q) &&
      id === "SME1338" &&
      !/15|muoi lam|fifteen/.test(q)
    )
      return answer(
        t(
          "Mẫu chỉ có kịch bản gia hạn 15 ngày. Hãy chọn câu hỏi gợi ý.",
          "Only the 15-day extension is available. Select the suggested question.",
        ),
      );
    if (
      /phuong an.*khac|thay the|thu som|alternative|early collection/.test(q) ||
      (id === "SME1338" && /gia han|extend/.test(q))
    )
      return answer(
        t(...s.alternative),
        t("Phương án thay thế", "Alternative"),
      );
    if (/soan|nhap|tom tat|draft|summary|summari/.test(q))
      return answer(
        [t(...s.purpose), t(...s.source), t(...s.warning)].join(" "),
        t("Phương án và rủi ro", "Plan and risks"),
      );
    if (
      /nguon tra|tra no|repayment|hoa don|invoice|tuan 26|week 26|w26/.test(q)
    )
      return answer(
        t(...s.source) + " " + t(...s.warning),
        t("Dòng tiền và rủi ro", "Cash flow and risks"),
      );
    if (/vi sao|tai sao|khong vay|why|borrow|nhu cau|muc dich|funding/.test(q))
      return answer(
        t(...s.purpose) + " " + t(...s.warning),
        t("Căn cứ phương án", "Rationale"),
      );
    answer(
      t(
        "Mẫu chưa có câu trả lời cho nội dung này. Hãy chọn một câu gợi ý hoặc tự soạn trong hồ sơ.",
        "No sample answer is available. Choose a suggestion or write your own draft.",
      ),
    );
  }
  const row = index !== undefined ? snapshots[index] : undefined;
  const combined = [note, reply?.answer].filter(Boolean).join("\n\n");
  const added = !!reply && note.endsWith(reply.answer);
  return (
    <>
      <button className="ask-ai" onClick={() => dialog.current?.showModal()}>
        <Sparkles />
        {t("Trợ lý AI", "AI assistant")}
      </button>
      <dialog
        className="assistant"
        ref={dialog}
        aria-labelledby="assist-title"
        onClose={() => {
          set(undefined);
          pick(undefined);
          write("");
        }}
      >
        <header className="row">
          <div>
            <b id="assist-title">
              <Sparkles /> {t("Trợ lý CashCompass", "CashCompass assistant")}
            </b>
            <small>
              {id} ·{" "}
              {t(
                "Mô phỏng bằng câu trả lời mẫu",
                "Simulated with sample replies",
              )}
            </small>
          </div>
          <button
            aria-label={t("Đóng", "Close")}
            onClick={() => dialog.current?.close()}
          >
            <X />
          </button>
        </header>
        <div className="answers" key={reply?.question}>
          <small>
            {t(
              "Dữ liệu giả định · Không nhập thông tin cá nhân",
              "Illustrative figures · Do not enter personal data",
            )}
          </small>
          {!reply && (
            <>
              <h2>
                {t(
                  "Bạn muốn kiểm tra điều gì?",
                  "What would you like to check?",
                )}
              </h2>
              <p>
                {t(...s.title)} · {short(s.need)}
              </p>
            </>
          )}
          {reply && (
            <div aria-live="polite">
              <p className="query">{reply.question}</p>
              <p className="answer">{reply.answer}</p>
              {reply.delay && (
                <>
                  <div className="scopes">
                    {[1, 2, 4, 5].map((i) => (
                      <button
                        key={i}
                        aria-pressed={index === i}
                        onClick={() => pick(i)}
                      >
                        {i < 3
                          ? t("Một hóa đơn", "One invoice")
                          : t("Tất cả", "All receipts")}{" "}
                        · {(i % 3) * 7} {t("ngày", "days")}
                      </button>
                    ))}
                  </div>
                  {row && (
                    <div className="simulator">
                      <small>
                        {t("Mẫu 26 tuần", "26-week sample")} · SME1091 ·{" "}
                        {index! < 3
                          ? "AR-SME1091-0061"
                          : t("Tất cả khoản thu", "All receipts")}
                      </small>
                      <Comparison
                        base={snapshots[0].balances}
                        next={row.balances}
                        baseNeed={snapshots[0].need}
                        need={row.need}
                        outside={row.outside}
                      />
                    </div>
                  )}
                </>
              )}
              {reply.source && (
                <>
                  <small>
                    {t("Nguồn", "Source")} · {id} · {reply.source}
                  </small>
                  <button
                    className="ask-ai"
                    disabled={added || combined.length > 1200}
                    onClick={() => append(combined)}
                  >
                    <FilePlus2 />
                    {added
                      ? t("Đã thêm vào bản nháp", "Added to draft")
                      : combined.length > 1200
                        ? t(
                            "Vượt giới hạn 1.200 ký tự",
                            "Exceeds 1,200 characters",
                          )
                        : t("Thêm vào bản nháp", "Append to draft")}
                  </button>
                </>
              )}
            </div>
          )}
          <div className="suggestions">
            {questions.map((q) => (
              <button key={q} onClick={() => ask(q)}>
                {q}
              </button>
            ))}
          </div>
        </div>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            ask(input);
          }}
        >
          <input
            maxLength={220}
            aria-label={t("Câu hỏi", "Question")}
            placeholder={t("Hỏi về hồ sơ này…", "Ask about this case…")}
            value={input}
            onChange={(e) => write(e.target.value)}
          />
          <button
            disabled={!input.trim()}
            aria-label={t("Gửi câu hỏi", "Send question")}
          >
            <ArrowUp />
          </button>
        </form>
      </dialog>
    </>
  );
}
