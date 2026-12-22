const base = "http://127.0.0.1:8768/";
const storage = chrome.storage.local;
const badge = text => chrome.action.setBadgeText({text});

async function request(path, options) {
  return fetch(base + "api/extension/" + path, {
    ...options, redirect:"error", credentials:"omit", cache:"no-store",
    signal:AbortSignal.timeout(7000)
  });
}

async function refresh(code) {
  if (code) {
    const response = await request("pair", {
      method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({code})
    });
    if (!response.ok) return {error:"Mã sai, đã dùng hoặc hết hạn."};
    const {token,id} = await response.json();
    await storage.set({token,id,last:null});
  }
  const {token,id,last} = await storage.get(["token","id","last"]);
  if (!token) return {pair:true};
  const response = await request("summary", {headers:{Authorization:"Bearer "+token}});
  if (response.status === 401) {
    await storage.clear();
    await badge("");
    return {pair:true,error:"Quyền đã bị thu hồi. Hãy ghép nối lại."};
  }
  if (!response.ok) throw Error();
  const {counts,recent} = await response.json();
  const total = counts.log + counts.block;
  await badge(total > 999 ? "999+" : String(total));
  const newest = Math.max(last || 0, ...recent.map(r=>r.id));
  if (last != null && recent.some(r=>r.id > last && ["log","block"].includes(r.action))) {
    await chrome.notifications.create("guard", {
      type:"basic", iconUrl:"icon.png", title:"SQLi Guard",
      message:"Có cảnh báo mới. Mở Dashboard để kiểm tra."
    }).catch(()=>{});
  }
  await storage.set({last:newest});
  return {id,counts,recent};
}

let queue = Promise.resolve();
function schedule(code) {
  queue = queue.then(()=>refresh(code)).catch(async()=>{
    await badge("!");
    return {error:"Không thể cập nhật. Kiểm tra Dashboard rồi thử lại."};
  });
  return queue;
}
function start() {
  chrome.alarms.create("sync",{periodInMinutes:1});
  schedule();
}
chrome.runtime.onInstalled.addListener(start);
chrome.runtime.onStartup.addListener(start);
chrome.alarms.onAlarm.addListener(a=>{if(a.name==="sync") schedule()});
chrome.runtime.onMessage.addListener((msg,sender,reply)=>{
  if(sender.id !== chrome.runtime.id) return;
  schedule(msg.code).then(reply);
  return true;
});
chrome.notifications.onClicked.addListener(()=>chrome.tabs.create({url:base}));
