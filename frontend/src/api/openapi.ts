// OpenAPI 3.0 adapter; never imports fixtures. Responses with unspecified schema fail closed.
type Json = Record<string,unknown>;
const obj=(x:unknown):x is Json=>!!x&&typeof x==="object"&&!Array.isArray(x);
const assert=(ok:unknown,msg="Phản hồi máy chủ không hợp lệ"):void=>{if(!ok)throw new Error(msg)};
const str=(x:unknown):x is string=>typeof x==="string"&&x.length>0;
const int=(x:unknown):x is number=>typeof x==="number"&&Number.isSafeInteger(x);
const num=(x:unknown):x is number=>typeof x==="number"&&Number.isFinite(x);
const truth=(x:unknown)=>typeof x==="boolean";
const date=(x:unknown)=>typeof x==="string"&&/^\d{4}-\d{2}-\d{2}$/.test(x)&&!Number.isNaN(Date.parse(x));
const base=(import.meta.env.VITE_API_BASE_URL||"").replace(/\/$/,"").replace(/\/api(?:\/v1)?$/,"");
export class ApiError extends Error {
 constructor(public status:number,message:string){super(message)}
}
export type Identity={id:string;role:"rm"|"reviewer"|"sme";sme_id?:string};
export class OpenApi {
 private token="";
 identity:Identity|null=null;
 async call(path:string,method="GET",body?:unknown){
  if(!path.startsWith("/api/"))throw Error("Sai API path");
  let response:Response;
  try{response=await fetch(base+path,{method,headers:{Accept:"application/json",...(body===undefined?{}:{"Content-Type":"application/json"}),...(this.token?{Authorization:"Bearer "+this.token}:{})},body:body===undefined?undefined:JSON.stringify(body),signal:AbortSignal.timeout(10000),cache:"no-store"});}
  catch{throw new ApiError(0,"Không kết nối được hoặc hết thời gian chờ. Thử lại.");}
  if(!response.ok)throw new ApiError(response.status,({401:"Phiên đăng nhập hết hạn.",403:"Bạn không có quyền truy cập.",404:"Không tìm thấy dữ liệu.",409:"Xung đột trạng thái. Tải lại.",422:"Dữ liệu đầu vào không hợp lệ."} as Record<number,string>)[response.status]||"Máy chủ lỗi ("+response.status+").");
  try{const value=await response.json();assert(obj(value)||Array.isArray(value));return value;}
  catch{throw new ApiError(response.status,"Phản hồi máy chủ không hợp lệ.");}
 }
 health(){return this.call("/api/health")}
 users(){return this.call("/api/users")}
 async signIn(user:string,sme_id?:string){
  this.logout();
  const v=await this.call("/api/session","POST",{user,...(sme_id?{sme_id}:{})});
  assert(obj(v)&&str(v.token)&&obj(v.user),"Thiếu định danh phiên");
  const u=v.user as Json;
  const role=u.role==="credit_checker"?"reviewer":u.role;
  assert(str(u.id)&&u.id===user&&["rm","reviewer","sme"].includes(String(role))&&(role!=="sme"||u.sme_id===sme_id),"Máy chủ chưa xác nhận đúng vai trò/hồ sơ");
  this.token=v.token;this.identity={id:u.id as string,role:role as Identity["role"],sme_id:u.sme_id as string|undefined};return this.identity;
 }
 logout(){this.token="";this.identity=null}
 private casePath(id:string,leaf:string){
  assert(this.identity&&str(id)&&/^SME\d+$/.test(id)&&(this.identity.role!=="sme"||this.identity.sme_id===id),"Sai quyền hoặc hồ sơ");
  return "/api/cases/"+encodeURIComponent(id)+"/"+leaf;
 }
 portfolio(q=""){assert(this.identity&&this.identity.role!=="sme","Không có quyền danh mục");return this.call("/api/portfolio?"+new URLSearchParams({q,limit:"60"}))}
 methodology(){return this.call("/api/methodology")}
 products(){return this.call("/api/products")}
 async consent(id:string){const v=await this.call(this.casePath(id,"consent"));assert(obj(v)&&v.sme_id===id&&truth(v.customer_data)&&truth(v.cic),"Chưa xác nhận trạng thái quyền");return {customer_data:v.customer_data as boolean,cic:v.cic as boolean}}
 setConsent(id:string,granted:boolean){assert(this.identity?.role==="sme","Chỉ SME xác nhận trực tiếp");return this.call(this.casePath(id,"consent"),"POST",{types:["cic","customer_data"],granted,method:"web"})}
 async advice(id:string){
  const c=await this.consent(id);
  if(this.identity?.role!=="sme")assert(c.customer_data&&c.cic,"Cần SME cấp quyền trước khi mở hồ sơ");
  const v=await this.call(this.casePath(id,"advice"));
  assert(obj(v)&&v.sme_id===id&&truth(v.advice_visible)&&obj(v.forecast),"Thiếu định danh phản hồi hoặc dự báo");
  const f=v.forecast as Json;
  assert(["opening_balance","buffer","min_balance","min_week","factual_deficit","need"].every(k=>int(f[k]))&&[f.first_negative_week,f.first_below_buffer_week].every(x=>x===null||int(x))&&(f.need_date===null||date(f.need_date))&&Array.isArray(f.weeks)&&f.weeks.length===26,"Sai cấu trúc dự báo");
  const weeks=f.weeks as Json[];
  assert(weeks.every((w,i)=>obj(w)&&w.week===i+1&&date(w.start)&&date(w.end)&&["inflow","outflow","closing"].every(k=>int(w[k]))&&truth(w.below_buffer)&&truth(w.negative)),"Sai bảng tuần");
  const visible=c.customer_data&&c.cic&&v.advice_visible===true;
  const owner=this.identity?.role==="sme";
  if(owner)return {forecast:f,visible,evaluations:[] as Json[],recommendation:null};
  assert(Array.isArray(v.evaluations)&&obj(v.recommendation),"Thiếu kết quả engine");
  const rows=v.evaluations as Json[];
  assert(rows.every(p=>obj(p)&&str(p.product_code)&&str(p.provider)&&truth(p.eligible)&&truth(p.viable)&&["amount","usage_days","total_cost","disbursement_days"].every(k=>int(p[k]))&&num(p.coverage)&&num(p.rate)&&(p.rank===null||int(p.rank))),"Sai dữ liệu xếp hạng");
  return {forecast:f,visible,evaluations:rows,recommendation:v.recommendation as Json};
 }
 scenario(id:string,adjustments:Json[]){return this.call(this.casePath(id,"scenario"),"POST",{adjustments})}
 narrative(id:string,lang="vi"){return this.call(this.casePath(id,"narrative")+"?lang="+lang)}
 chat(id:string,message:string){assert(message.trim()&&message.length<=1000,"Câu hỏi không hợp lệ");return this.call(this.casePath(id,"chat"),"POST",{message,lang:"vi"})}
 documents(id:string){return this.call(this.casePath(id,"documents"))}
 // Review writes withheld from the UI until selected-plan/version/authority extensions agreed.
 submitReview(id:string,rm_note:string,narrative:Json){assert(this.identity?.role==="rm","Chỉ RM gửi duyệt");return this.call(this.casePath(id,"review"),"POST",{rm_note,narrative})}
 decide(rid:string,action:"approve"|"reject"|"request_changes",comment:string){assert(this.identity?.role==="reviewer"&&(action==="approve"||comment.trim()),"Không có quyền hoặc thiếu nhận xét");return this.call("/api/reviews/"+encodeURIComponent(rid)+"/decision","POST",{action,comment})}
 reviews(){return this.call("/api/reviews")}
 review(rid:string){return this.call("/api/reviews/"+encodeURIComponent(rid))}
 async report(id:string){const c=await this.consent(id);assert(c.customer_data&&c.cic,"Quyền đã bị rút");const v=await this.call(this.casePath(id,"report"));assert(obj(v)&&v.sme_id===id&&str(v.review_id)&&str(v.customer_message)&&str(v.disclaimer),"Chưa có báo cáo xác thực");return v as Json}
 audit(id:string){return this.call(this.casePath(id,"audit"))}
}
