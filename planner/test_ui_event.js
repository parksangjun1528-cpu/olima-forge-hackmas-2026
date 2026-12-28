"use strict";
const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict"),path=require("node:path");
const els={genre:{value:"RPG"},addon:{value:""},"plan-output":{textContent:""},"plan-button":{addEventListener(type,fn){assert.equal(type,"click");this.click=fn;}}};
const ctx=vm.createContext({document:{getElementById(id){assert.ok(els[id]);return els[id];}}});
for(const f of ["planner_core.js","planner_ui.js"])vm.runInContext(fs.readFileSync(path.join(__dirname,"..","demo",f),"utf8"),ctx);
els["plan-button"].click();assert.ok(els["plan-output"].textContent.includes("core"));assert.ok(els["plan-output"].textContent.split(String.fromCharCode(10)).length>=4);assert.ok(els["plan-output"].textContent.includes("No engine execution"));
els.genre.value="TURN_BASED";els.addon.value="realtime_mode";els["plan-button"].click();assert.ok(els["plan-output"].textContent.includes("HOLD - conflict"));assert.ok(els["plan-output"].textContent.includes("realtime_mode vs turn_mode"));
els.genre.value="INVALID";els["plan-button"].click();assert.equal(els["plan-output"].textContent,"HOLD - invalid request");
console.log("Local JS DOM-stub click, conflict, invalid input: 3/3 PASS; not a browser render.");
