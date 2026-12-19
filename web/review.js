"use strict";
const el = id => document.getElementById(id);
const labels = {sqli:"SQLi", other:"Loại khác", unsure:"Chưa rõ"};
let rows = [], index = 0, busy = false;
const drafts = new Map();
function go(i) {
  if (busy || i < 0 || i >= rows.length) return;
  if (!rows[index].decision) drafts.set(index,[el("review").elements.decision.value,el("note").value]);
  index = i;
  render();
}
function render() {
  const r = rows[index], done = rows.filter(x=>x.decision);
  el("app").hidden = false;
  el("app").style.display = "";
  el("count").textContent = done.length + " / " + rows.length + " đã lưu";
  el("bar").max = rows.length;
  el("bar").value = done.length;
  el("number").textContent = "Mẫu " + (index+1);
  el("key").textContent = r.id;
  el("payload").textContent = r.text;
  el("review").hidden = !!r.decision;
  el("feedback").hidden = !r.decision;
  el("review").reset();
  if (r.decision) {
    el("result").textContent = "Đã lưu · " + labels[r.decision];
    el("memo").textContent = r.note;
    el("why").textContent = r.why;
    const flag = v => v ? "Cảnh báo" : "Không cảnh báo";
    el("models").textContent = "LR — " + flag(r.lr) + "  ·  SVM — " + flag(r.svm);
  } else if (drafts.has(index)) {
    const [d,n] = drafts.get(index);
    el("review").elements.decision.value = d;
    el("note").value = n;
  }
  el("prev").disabled = !index;
  el("next").disabled = index === rows.length-1;
  el("remaining").disabled = rows.length === done.length;
  el("grid").replaceChildren(...rows.map((x,i)=>{
    const b = document.createElement("button");
    b.textContent = i+1;
    b.className = (x.decision?"done ":"") + (i===index?"here":"");
    b.onclick = ()=>go(i);
    return b;
  }));
  const positive = done.filter(x=>x.decision==="sqli");
  el("stats").textContent = Object.entries(labels).map(([k,v])=>v+" · "+done.filter(x=>x.decision===k).length).join("\n") +
    (positive.length ? "\n\nTrong "+positive.length+" mẫu bạn chọn SQLi, LR cảnh báo "+positive.filter(x=>x.lr).length+", SVM cảnh báo "+positive.filter(x=>x.svm).length+"." : "");
}
async function request(url,options) {
  const response = await fetch(url,options);
  if (!response.ok) {
    const data = await response.json().catch(()=>null);
    throw Error(typeof data?.detail === "string" ? data.detail : "Không thể đọc hoặc lưu dữ liệu.");
  }
  return response.json();
}
el("review").onsubmit = async event=>{
  event.preventDefault();
  if(busy) return;
  busy = true;
  el("review").inert = true;
  el("error").textContent = "";
  try {
    const body = {decision:el("review").elements.decision.value,note:el("note").value};
    rows = await request("/rows/"+rows[index].id,{method:"POST",headers:{"Content-Type":"application/json","X-Review":"1"},body:JSON.stringify(body)});
    drafts.delete(index);
    render();
  } catch(e) {el("error").textContent = e.message;}
  finally {busy=false;el("review").inert=false;}
};
el("prev").onclick=()=>go(index-1);
el("next").onclick=()=>go(index+1);
el("remaining").onclick=()=>{
  for(let i=1;i<=rows.length;i++){
    const k=(index+i)%rows.length;
    if(!rows[k].decision){go(k);break;}
  }
};
request("/rows").then(data=>{
  rows=data;
  index=Math.max(0,rows.findIndex(r=>!r.decision));
  render();
}).catch(e=>{el("error").textContent=e.message;});
