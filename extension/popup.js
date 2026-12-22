const select = selector=>document.querySelector(selector);
const actions = {log:"Cảnh báo",block:"Đã chặn",incomplete:"Kiểm tra thiếu"};
async function update(code) {
  select("form").hidden = true;
  select("#sync").disabled = true;
  select("strong").textContent = "";
  select("ul").replaceChildren();
  select("#status").textContent = "Đang cập nhật…";
  const result = await chrome.runtime.sendMessage({code}).catch(()=>({error:"Hãy mở lại tiện ích."}));
  select("#sync").disabled = false;
  select("form").hidden = !(result.pair || (code && result.error));
  select("#status").textContent = result.error || (result.pair ? "Chưa ghép nối" : "Chrome #"+result.id+" · Chỉ đọc");
  if (!result.counts) return;
  const c = result.counts;
  select("strong").textContent = c.log+" cảnh báo · "+c.block+" đã chặn";
  for (const event of result.recent) {
    const li = document.createElement("li");
    li.textContent = "#"+event.id+" · "+new Date(event.ts).toLocaleTimeString("vi-VN")+" · "+actions[event.action];
    select("ul").append(li);
  }
}
select("form").onsubmit = e=>{
  e.preventDefault();
  const code = select("input").value.trim();
  select("input").value = "";
  update(code);
};
select("#open").onclick = ()=>chrome.tabs.create({url:"http://127.0.0.1:8768/"});
select("#sync").onclick = ()=>update();
update();
