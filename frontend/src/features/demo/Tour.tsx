import { useEffect, useState, type ReactNode } from "react";
import { ArrowLeft, ArrowRight, Play, Pause, RotateCcw, CircleCheck, Store, Truck, Factory, PackageOpen } from "lucide-react";
import { useCopy } from "../../lib/language";
import { useMoney } from "../../lib/money";
import { series, buffers } from "../landing/sample";
import { snapshots } from "../simulation/publicData";
import { samples } from "../advice/samples";
import "./Tour.css";

type Case = keyof typeof series;
type Props = { id?: string; stage: string; phone: (tab: string, delay: number, onDelay?: (delay:number)=>void) => ReactNode };
const order: Case[] = ["SME0009", "SME1091", "SME0007", "SME1338"];
const icons = { SME0009: PackageOpen, SME1091: Factory, SME0007: Truck, SME1338: Store };

function useScripts() {
  const t = useCopy();
  return {
    SME0009: {
      title: t("Nhập hàng trước mùa bán", "Stocking up for peak season"),
      intro: t("Nhà phân phối phải trả tiền hàng vào 25/12, trước khi thu được tiền bán hàng. Nguồn nào có thể bù khoảng trống này?", "A distributor must pay suppliers on 25 Dec before customers pay. What can bridge the gap?"),
      cause: t("Tiền nhập hàng kéo số dư xuống thấp nhất ở tuần 4. Phải đến tuần 21 thì số dư mới dương trở lại.", "A supplier payment drives cash to its low in week 4. It only turns positive again in week 21."),
      test: t("Thử thêm vốn chủ ở tuần đầu. Đối chiếu số dư mới tại tuần 4 với mức dự phòng cần giữ.", "Add owner funds in week 1. Compare the new balance in week 4 with the safety buffer."),
      compare: t("So sánh thị trường với phạm vi chỉ có VPBank. Kiểm tra bên nào kịp hạn trả hàng, chi phí và khả năng lùi hạn.", "Compare the market with VPBank alone. Check timing, costs and whether the supplier could extend the deadline."),
      check: t("Tuần 21 có số dư dương nhưng chưa rõ bên nào trả tiền. Cần xác minh bên trả, hóa đơn, số tiền và ngày thu.", "A positive balance in week 21 does not identify the payer. Verify the payer, invoice, amount and date."),
      takeaway: t("Dòng tiền phục hồi và bằng chứng trả nợ là hai việc khác nhau.", "Cash recovery and verified repayment evidence are distinct."),
    },
    SME1091: {
      title: t("Khách hàng trả chậm", "Late customer payments"),
      intro: t("Xưởng cơ khí chờ một khoản thu lớn. Nếu một hóa đơn trễ 14 ngày, ảnh hưởng có giống khi tất cả khách hàng cùng trả chậm?", "A machine shop is waiting for a large payment. Does a single invoice arriving 14 days late have the same effect as every customer paying late?"),
      cause: t("Số dư thấp nhất ở tuần 4. Khoản thu ngày 11/02/2027 nằm ở tuần 11, sau thời điểm thiếu hụt lớn nhất.", "Cash reaches its low in week 4. The receipt due on 11 Feb 2027 falls in week 11, after that low."),
      test: t("Nếu hóa đơn tuần 11 trễ 14 ngày, mức thiếu lớn nhất vẫn ở tuần 4. Nếu mọi khoản thu cùng trễ 14 ngày, số dư âm từ tuần 2.", "Delaying the week 11 invoice leaves the week 4 low unchanged. Delaying all receipts pushes cash below zero in week 2."),
      compare: t("Trong phạm vi VPBank, đối chiếu bao thanh toán với các sản phẩm khác và phương án bên mua trả sớm.", "Within VPBank, compare factoring with other available products and early payment from the buyer."),
      check: t("Xác nhận công nợ và ngày thu với bên mua. Tránh tính cùng một hóa đơn cho cả thu sớm và bao thanh toán.", "Verify the amount and payment date with the buyer. Avoid counting the same invoice for both early payment and factoring."),
      takeaway: t("Cùng trễ 14 ngày, phạm vi khoản thu bị ảnh hưởng quyết định mức thiếu hụt.", "With the same 14-day delay, the impact depends on which receipts move."),
    },
    SME0007: {
      title: t("Chi phí vượt lợi nhuận gộp", "Costs exceed gross profit"),
      intro: t("Doanh nghiệp vận tải có tài sản bảo đảm nhưng liên tục mất tiền. Vay thêm có giúp hoạt động tự trang trải được chi phí?", "A carrier has collateral but keeps losing cash. Could borrowing make operations self-sustaining?"),
      cause: t("Biên lợi nhuận gộp 15,24% thấp hơn tỷ lệ chi phí vận hành 25,14%. Số dư tiếp tục giảm từ tuần 13 đến tuần 26.", "A 15.24% gross margin falls short of operating expenses at 25.14% of sales. Cash deteriorates from week 13 to week 26."),
      test: t("Thử bổ sung vốn một lần. Đường số dư dịch lên nhưng chi phí vận hành vẫn vượt phần lãi gộp.", "Try a one-off capital injection. The balance shifts up but operating costs still exceed gross profit."),
      compare: t("Đối chiếu số dư cuối kỳ sau khi hoàn trả khoản vay với phương án thu hồi công nợ và rà soát chi phí.", "Compare closing cash after loan repayment with collecting overdue invoices and reviewing costs."),
      check: t("Người kiểm soát kiểm tra khả năng tạo tiền từ vận hành. Có tài sản thế chấp chưa chứng minh được nguồn trả.", "The reviewer checks whether operations generate cash. Collateral alone cannot establish repayment capacity."),
      takeaway: t("Vay thêm để bù lỗ kéo dài làm tăng chi phí. Cần xem lại giá vận tải và chi phí vận hành.", "Borrowing to cover recurring losses adds costs. Freight pricing and operating expenses need review."),
    },
    SME1338: {
      title: t("Hóa đơn đến hạn thứ Bảy", "A bill due on Saturday"),
      intro: t("Ngày 03/12, hộ kinh doanh còn hai ngày để trả tiền hàng. Nếu nhà cung cấp cho thêm thời gian, còn thiếu bao nhiêu?", "On 3 Dec, a small business has two days to pay its supplier. How much would it still need with an extension?"),
      cause: t("Khoản chi ngày 05/12/2026 đến trước dòng thu. Ngày đến hạn rơi vào thứ Bảy nên phải kiểm tra cả thời gian xử lý.", "The 5 Dec 2026 payment precedes receipts. It falls on Saturday, so processing time matters too."),
      test: t("Nếu nhà cung cấp đồng ý lùi 15 ngày đến 20/12, nhu cầu vẫn còn 352 triệu đồng. Đối chiếu với dự báo gốc.", "If the supplier agrees to move payment by 15 days to 20 Dec, VND 352m is still needed. Compare with the baseline."),
      compare: t("Trong phạm vi VPBank, đối chiếu thời gian xử lý với hạn chi. Hộ kinh doanh còn thiếu đăng ký kinh doanh và ủy quyền tra cứu CIC.", "Compare VPBank processing time with the deadline. Business registration and CIC authorization are outstanding."),
      check: t("Khoản thu ngày 28/12 chưa được xác nhận và chưa đủ trả toàn bộ nghĩa vụ. Kiểm tra nguồn còn thiếu và dự thảo phương án sử dụng vốn.", "The unconfirmed 28 Dec receipt cannot cover the full obligation. Check the remaining sources and the draft funding plan."),
      takeaway: t("Gia hạn giúp giảm áp lực, nhưng vẫn cần xác minh lịch xử lý, nguồn trả và chứng từ.", "An extension eases pressure. Timing, repayment evidence and documents still need verification."),
    },
  };
}

function Trace({id}: {id: Case}) {
  const values = series[id];
  const high = Math.max(...values), low = Math.min(...values);
  const y = (n: number) => 5 + (high - n) * 42 / (high - low);
  return <svg className="ct-trace" viewBox="0 0 160 52" aria-hidden="true">
    <path d={"M5 " + y(0) + "h150"} stroke="currentColor" opacity=".42" strokeDasharray="3 4"/>
    <polyline points={values.map((n,i) => [5+i*6, y(n)].join(",")).join(" ")} fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinejoin="round"/>
    <circle cx={5+values.indexOf(low)*6} cy={y(low)} r="4" fill="var(--red)"/>
  </svg>;
}

export function Tour({ id, stage, phone }: Props) {
  const scripts = useScripts();
  const t = useCopy();
  const {short} = useMoney();
  const selected = order.find(k => k === id);
  if (selected) return <Player key={selected} id={selected} stage={stage} phone={phone}/>;
  return <main className="ct-page ct-picker">
    <h1>{t("Doanh nghiệp của bạn đang gặp tình huống nào?", "What is happening at your business?")}</h1>
    <p>{t("Chọn một câu chuyện để khám phá dòng tiền trong 26 tuần với dữ liệu giả lập.", "Pick a story to explore 26 weeks of simulated cash flow.")}</p>
    <div className="ct-choices">
      {order.map(k => {
        const Icon = icons[k];
        return <a key={k} href={"#/demo/"+k+"/intro"}>
          <span className="ct-row"><Icon aria-hidden="true"/><ArrowRight aria-hidden="true"/></span>
          <h2>{scripts[k].title}</h2>
          <p>{scripts[k].intro}</p>
          <span className="ct-row"><span>{t("Số dư thấp nhất", "Lowest balance")}<strong>{short(Math.min(...series[k]))} ₫</strong></span><Trace id={k}/></span>
        </a>;
      })}
    </div>
  </main>;
}

function Player({ id, stage, phone }: Props & {id: Case}) {
  const script = useScripts()[id];
  const t = useCopy();
  const { short, amount } = useMoney();
  const [playing, setPlaying] = useState(false);
  const [delay, setDelay] = useState(2);
  const base = "#/demo/" + id + "/";
  const result = stage === "result";
  const step = /^[1-6]$/.test(stage) ? Number(stage) : 0;
  const next = base + (step === 6 ? "result" : "step/" + (step+1));
  const previous = base + (step <= 1 ? "intro" : "step/" + (step-1));
  const pause = () => setPlaying(false);
  const shock = step === 3 && id === "SME1091";
  useEffect(() => {
    if (!playing || !step) return;
    const compare = shock ? window.setTimeout(() => setDelay(5), 6000) : undefined;
    const timer = window.setTimeout(() => {
      if (step === 6) setPlaying(false);
      window.location.hash = next;
    }, 12000);
    const stopOnHide = () => { if (document.hidden) setPlaying(false); };
    document.addEventListener("visibilitychange", stopOnHide);
    return () => {
      window.clearTimeout(timer);
      window.clearTimeout(compare);
      document.removeEventListener("visibilitychange", stopOnHide);
    };
  }, [playing, step, next, shock]);
  const values = series[id], low = Math.min(...values);
  const first = values.findIndex(v => v < 0) + 1;
  const trough = values.indexOf(low) + 1;
  const tab = step < 3 ? "cash" : step === 3 ? "try" : step < 6 ? "files" : "report";
  const titles = [
    "",
    t("Số dư âm từ tuần ", "Cash falls below zero in week ") + first,
    t("Điều gì khiến tiền thiếu hụt?", "What causes the gap?"),
    t("Nếu thay đổi giả định thì sao?", "What if conditions change?"),
    t("So sánh cách xử lý", "Compare options"),
    t("Kiểm tra bằng chứng", "Verify the evidence"),
    t("Khi nào có thể xem tư vấn?", "When is advice visible?"),
  ];
  const info = [
    script.intro,
    t("Trong dự báo gốc 26 tuần, mức thiếu lớn nhất ở tuần ", "In the 26-week baseline, the peak gap comes in week ") + trough + t(". Mức dự phòng được tính riêng.", ". The safety buffer is separate."),
    script.cause, script.test, script.compare, script.check,
    t("Mở mục Tư vấn để xem trạng thái. Nội dung chỉ hiện khi còn quyền sử dụng dữ liệu và phiên bản hiện hành đã qua kiểm soát độc lập.", "Check Advice for status. Content requires active consent and independent review of the current version."),
  ];
  const actor = step === 4 ? t("Chuyên viên ngân hàng · mô phỏng", "Relationship manager · simulated") :
    step === 5 ? t("Kiểm soát độc lập · mô phỏng", "Independent reviewer · simulated") :
    t("Chủ doanh nghiệp", "Business owner");
  const evidence = [
    "", amount(-low), amount(buffers[id]),
    id === "SME0007" ? amount(values[12]) + " → " + amount(values[25]) : amount(samples[id].need),
    id === "SME1091" || id === "SME1338" ? "VPBank" : t("Thị trường", "Market"),
    t("Chỉ phát hành khi đủ điều kiện", "Release only after all checks pass"),
    t("Kiểm tra tư vấn không đồng nghĩa với duyệt vay.", "Advisory review does not grant loan approval."),
  ];
  const labels = ["", t("Thiếu hụt lớn nhất", "Peak shortfall"), t("Dự phòng an toàn", "Safety buffer"), id === "SME0007" ? t("Tuần 13 → Tuần 26", "Week 13 → Week 26") : t("Nhu cầu gốc gồm dự phòng", "Baseline need with buffer"), t("Phạm vi sản phẩm", "Product scope"), t("Quy tắc kiểm soát", "Review rule"), t("Lưu ý", "Important")];
  const nextId = order[(order.indexOf(id)+1)%order.length];
  if (!step) return <main className="ct-page ct-intro">
    <a className="ct-back" href="#/demo/cases"><ArrowLeft aria-hidden="true"/>{t("Đổi tình huống", "Switch story")}</a>
    <section>
      <div className="ct-row">{result ? <CircleCheck aria-hidden="true"/> : <Trace id={id}/>}<span>{result ? t("Tổng kết", "Recap") : t("6 bước · 72 giây", "6 steps · 72 seconds")}</span></div>
      <h1>{script.title}</h1><p>{result ? script.takeaway : script.intro}</p>
      <small>{t("Dữ liệu giả lập · Phát hướng dẫn không thay đổi quyền hoặc phát hành tư vấn.", "Synthetic data · Playback never changes consent or releases advice.")}</small>
      <div className="ct-tools">
        {result ? <>
          <a className="ct-fill" href={"#/demo/"+nextId+"/intro"}>{t("Tình huống tiếp theo", "Next story")}<ArrowRight aria-hidden="true"/></a>
          <a href={base+"step/1"} onClick={pause}><RotateCcw aria-hidden="true"/>{t("Xem lại", "Replay")}</a>
        </> : <>
          <a className="ct-fill" href={next} onClick={()=>{setDelay(2);setPlaying(true);}}><Play aria-hidden="true"/>{t("Xem tự động", "Play automatically")}</a>
          <a href={next} onClick={pause}>{t("Tự đi từng bước", "Step through it")}<ArrowRight aria-hidden="true"/></a>
        </>}
      </div>
    </section>
    {result && <a className="ct-back" href={"#/owner/"+id}>{t("Trải nghiệm trên điện thoại", "Explore the mobile view")}<ArrowRight aria-hidden="true"/></a>}
    {result && <a className="ct-back" href={"#/advice/"+id}>{t("Mở hồ sơ chuyên viên mô phỏng", "Open simulated staff workspace")}<ArrowRight aria-hidden="true"/></a>}
  </main>;
  return <main className="ct-page ct-stage">
    <div className="ct-row ct-title">
      <h1>{script.title}</h1>
      <a className="ct-back" href="#/demo/cases">{t("Đổi tình huống", "Switch story")}</a>
    </div>
    <div className="ct-layout">
      <div className="ct-device" onPointerDown={pause} onFocus={pause}>
        {phone(tab, shock ? delay : 0, shock ? setDelay : undefined)}
      </div>
      <section className="ct-panel" aria-label={t("Hướng dẫn", "Walkthrough")}>
        <div className="ct-row"><strong>{actor}</strong><span>{t("Bước ", "Step ")}{step}/6</span></div>
        <div className="ct-progress" aria-hidden="true">{[1,2,3,4,5,6].map(i=><i key={i} data-lit={i<=step}/>)}</div>
        <div aria-live="polite" aria-atomic="true">
          <h2>{titles[step]}</h2>
          <p>{info[step]}</p>
        </div>
        {shock ? <div className="ct-shock">
          {[2,5].map(i=><button key={i} aria-pressed={delay===i} onClick={()=>{pause();setDelay(i);}}>
            {i===2 ? t("Một hóa đơn", "One invoice") : t("Tất cả khoản thu", "All receipts")} +14 {t("ngày", "days")}
            <strong>{short(snapshots[i].need)} ₫</strong>
          </button>)}
        </div> : <div className="ct-fact">{labels[step]}<strong>{evidence[step]}</strong></div>}
        <div className="ct-controls">
          <a className="ct-back" href="#overview">{t("Thoát", "Exit")}</a>
          <div className="ct-tools">
            <a href={previous} onClick={pause}><ArrowLeft aria-hidden="true"/>{t("Lùi", "Back")}</a>
            <button onClick={()=>setPlaying(p=>!p)}>{playing ? <Pause aria-hidden="true"/> : <Play aria-hidden="true"/>}{playing?t("Tạm dừng", "Pause"):t("Phát","Play")}</button>
            <a className="ct-fill" href={next} onClick={pause}>{step===6?t("Tổng kết", "Recap"):t("Tiếp","Next")}<ArrowRight aria-hidden="true"/></a>
          </div>
        </div>
      </section>
    </div>
  </main>;
}
