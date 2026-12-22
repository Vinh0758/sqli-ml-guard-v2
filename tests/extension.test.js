const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

test("pair, suppress historical and duplicate notifications, revoke", async () => {
  let state = {}, alerts = 0, badge, id = 5, revoked = false;
  const event = {addListener(){}};
  const chrome = {
    storage:{local:{
      get:async()=>state, set:async fields=>Object.assign(state,fields), clear:async()=>{state={}}
    }},
    action:{setBadgeText:({text})=>{badge=text}},
    runtime:{onInstalled:event,onStartup:event,onMessage:event},
    alarms:{onAlarm:event},
    notifications:{onClicked:event,create:async()=>{alerts++}}
  };
  async function fetch(url, options) {
    assert.equal(options.credentials,"omit");
    assert.equal(options.redirect,"error");
    if(url.endsWith("/pair")) return Response.json({id:1,token:"sample"});
    assert.equal(options.headers.Authorization,"Bearer sample");
    if(revoked) return new Response(null,{status:401});
    return Response.json({counts:{log:1,block:2},recent:[{id,action:"log"}]});
  }
  const ctx = vm.createContext({chrome,fetch,AbortSignal});
  vm.runInContext(fs.readFileSync("extension/worker.js","utf8"),ctx);
  assert.equal((await ctx.schedule()).pair,true);
  assert.equal((await ctx.schedule("code")).id,1);
  assert.equal(alerts,0);
  assert.equal(badge,"3");
  id++;
  await Promise.all([ctx.schedule(),ctx.schedule()]);
  assert.equal(alerts,1);
  revoked = true;
  assert.equal((await ctx.schedule()).pair,true);
  assert.equal(state.token,undefined);
  assert.equal(badge,"");
});
